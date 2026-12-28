"""Check the actual staged packages on the ARM64 runner and bundle their source."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

repo, tag, sha = (os.environ[key] for key in ("GITHUB_REPOSITORY", "TAG", "UPSTREAM_SHA"))
up = Path("upstream")
out = Path("packages")
base = "TailRemote-windows-arm64"
setup = out / (base + "-setup.exe")
portable = out / (base + ".zip")
source = out / (base + "-source.zip")


def check_arm(path):
    data = path.read_bytes()
    pe = struct.unpack_from("<I", data, 60)[0]
    if data[:2] != b"MZ" or data[pe:pe + 6] != b"PE\0\0\x64\xaa":
        raise ValueError(f"{path} is not an ARM64 PE file")
    print(f"ARM64 (0xAA64) verified: {path.name}")


check_arm(setup)
with tempfile.TemporaryDirectory() as temp, ZipFile(portable) as archive:
    root = Path(temp)
    archive.extractall(root)
    bundle = root / "TailRemote"
    for name in ["TailRemote.exe", "tailremote.com"]:
        check_arm(bundle / name)
    for name in ["Web/index.html", "LICENSE", "THIRD_PARTY_LICENSES.md"]:
        if not (bundle / name).stat().st_size:
            raise ValueError(name)
    if f"{repo}/releases/download/{tag}/{source.name}" not in (bundle / "Web/index.html").read_text("utf-8"):
        raise ValueError("Viewer source link missing")
    help_text = subprocess.check_output([str(bundle / "tailremote.com"), "--help"], stderr=subprocess.STDOUT, timeout=30)
    if b"Usage:" not in help_text or b"TailRemote" not in help_text:
        raise ValueError("Host/CLI smoke test failed")
    print("Packaged CLI and host passed --help")

    # Compare the installer's embedded stream with a tar of the portable files
    # using the same native decoder compiled for the bootstrapper.
    sys.path.insert(0, str((up / "windows").resolve()))
    from package_payload import files_in
    raw = root / "expected.tar"
    with tarfile.open(raw, "w", format=tarfile.USTAR_FORMAT) as tf:
        for path in files_in(bundle):
            entry = tarfile.TarInfo(path.relative_to(root).as_posix())
            entry.size, entry.mode = path.stat().st_size, 0o644
            with path.open("rb") as stream:
                tf.addfile(entry, stream)
    binary = setup.read_bytes()
    start = binary.index(b"TRL2\x30")
    lengths = struct.unpack_from("<4I", binary, start + 29)
    records = struct.unpack_from("<I", binary, start + 49)[0]
    payload = root / "payload.trl2"
    payload.write_bytes(binary[start:start + 53 + 8 * records + sum(lengths)])
    decoder = Path(os.environ["RUNNER_TEMP"]) / "tr/build-ARM64/Release/test_lzma_bcj.exe"
    # The shared round-trip entry handles both formats. The TRL2 test entry also
    # runs 10,000 mutations, which CTest covers separately on small samples.
    subprocess.run([decoder, "--verify-trl1", payload, raw], check=True, timeout=60)
    print("Native installer decoder reproduced the portable package")


def tracked(folder):
    names = subprocess.check_output(["git", "-C", str(folder), "ls-files", "-z"]).decode().split("\0")
    for name in filter(None, names):
        path = folder / name
        if not path.is_file() or not path.resolve().is_relative_to(folder.resolve()):
            raise ValueError(name)
        yield path, name


with ZipFile(source, "w", ZIP_DEFLATED) as dest:
    for path, name in tracked(up):
        dest.write(path, "TailRemote/" + name)
    dest.write(up / "ARM64-NOTICE.txt", "TailRemote/ARM64-NOTICE.txt")
    for path, name in tracked(Path(".")):
        dest.write(path, "packaging/" + name)
    tarball, = (up / "tailrtc/.deps/cache").glob("mbedtls-*.tar.bz2")
    dest.write(tarball, "TailRemote/tailrtc/.deps/cache/" + tarball.name)
    dest.writestr("SOURCE.txt", f"TailRemote {tag}\nhttps://github.com/LewisOrton/tailremote/commit/{sha}\n"
                  f"Applied ARM64 changes and Mbed TLS sources are under TailRemote/.\n"
                  f"Recipe: https://github.com/{repo}/commit/{os.environ['GITHUB_SHA']}\n"
                  "See packaging/README.md and packaging/build.ps1 for the build procedure.\n")
print(f"Bundled source for {sha}")
