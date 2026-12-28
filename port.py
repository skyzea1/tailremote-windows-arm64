"""Adapt a clean TailRemote release in place. Fail on unexpected upstream layouts."""
from datetime import datetime, timezone
from pathlib import Path
import re
import sys

DRIVER = "https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/download/26.12.3/VirtualDisplayDriver-ARM64.Driver.Only.zip"
ARM_SHA = "7cab01391c58219fd37d04d01114a1f9b55241c321b3b0b074ffbaa3868c2274"
X64_SHA = "9238068c6288e05445381e7bfb111d71e1a554d44f5f9293d5156d181c83c066"


def port(root, tag, repository):
    if not re.fullmatch(r"v?\d+\.\d+\.\d+(?:[-+][a-zA-Z0-9.+-]+)?", tag):
        raise ValueError("Expected a release version")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
        raise ValueError("Expected a GitHub repository")
    stamp = datetime.now(timezone.utc).date()
    notice = f"Modified {stamp} by {repository} for Windows 11 ARM64."
    url = f"https://github.com/{repository}/releases/download/{tag}/TailRemote-windows-arm64-source.zip"

    def edit(name, *rules):
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(name)
        data = path.read_text(encoding="utf-8-sig")
        for old, new in rules:
            if old in data:
                data = data.replace(old, new)
            elif new not in data:
                raise ValueError(f"Review upstream change in {name} near {old!r}")
        if name.endswith(".html"):
            data = data.replace("<!doctype html>", f"<!doctype html>\n<!-- {notice} -->")
        else:
            prefix = "#" if name.endswith(".ps1") else "//"
            data = f"{prefix} {notice}\n" + data
        path.write_text(data, encoding="utf-8", newline="\n")

    allow_arm = ("ValidateSet('x64')", "ValidateSet('x64','ARM64')")
    edit("windows/release.ps1", allow_arm)
    edit("windows/build.ps1", allow_arm, ("$platform='x64'", "$platform=$Architecture"))
    edit("tailrtc/scripts/build_mbedtls_min.ps1", allow_arm)
    edit("windows/host/updater/Updater.cpp", ('"windows-x64"', '"windows-arm64"'))
    # Only use an official driver with a known digest. Retain upstream WinVerifyTrust.
    edit("windows/host/VirtualDisplayPackage.cpp",
         ("windows-x64-vdd", "windows-arm64-vdd"),
         ('"https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/download/26.12.3/VirtualDisplayDriver-x64.Driver.Only.zip",\n'
          '            "https://dl.tailremote.com/drivers/vdd/26.12.3/VirtualDisplayDriver-x64.Driver.Only.zip"', f'"{DRIVER}"'),
         (X64_SHA, ARM_SHA))
    edit("windows/tests/test_privileged_boundaries.cpp", ("windows-x64-vdd", "windows-arm64-vdd"))
    # Expose the corresponding source to users of the network viewer.
    panel = '<div id="panelContent"></div>'
    edit("web/index.html", (panel, panel + '\n        <p class="sub" style="text-align:center">'
         f'<a href="{url}" target="_blank" rel="noopener noreferrer" style="color:inherit">'
         'Unofficial ARM64 build · AGPLv3 source</a></p>'))
    (root / "ARM64-NOTICE.txt").write_text(
        f"{notice}\nTailRemote {tag} by LewisOrton and contributors. See LICENSE and THIRD_PARTY_LICENSES.md.\n"
        f"Architecture, update platform, display driver and viewer source link adapted for ARM64.\n{url}\n",
        encoding="utf-8")


if __name__ == "__main__":
    port(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
