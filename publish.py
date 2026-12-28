"""Publish validated data only. This runs on a new runner with no upstream checkout."""
import hashlib
import os
from pathlib import Path
import subprocess
from urllib.parse import quote

from discover import api, ASSETS, TAG, UPSTREAM


def main():
    os.environ["GH_REPO"] = repo = os.environ["GITHUB_REPOSITORY"]
    tag, sha = os.environ["TAG"], os.environ["UPSTREAM_SHA"]
    if not TAG.fullmatch(tag):
        raise ValueError(tag)
    ref = quote(tag, safe="")
    info = api(f"repos/{UPSTREAM}/releases/tags/{ref}")
    if info["draft"] or info["tag_name"] != tag or api(f"repos/{UPSTREAM}/commits/refs/tags/{ref}")["sha"] != sha:
        raise ValueError("Upstream release changed during the build")
    latest = not info["prerelease"] and api(f"repos/{UPSTREAM}/releases/latest")["tag_name"] == tag
    assets = Path("packages")
    checksum = assets / "SHA256SUMS.txt"
    if {p.name for p in assets.iterdir()} != ASSETS - {checksum.name}:
        raise ValueError("Unexpected content in release artifact")
    lines = []
    for path in sorted(assets.iterdir()):
        if path.is_symlink() or not path.is_file() or not path.stat().st_size:
            raise ValueError(path)
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n")
    checksum.write_text("".join(lines))
    title = f"TailRemote {tag} for Windows 11 ARM64"
    notes = f"""Unofficial native ARM64 build of [TailRemote {tag}](https://github.com/{UPSTREAM}/releases/tag/{ref}) by LewisOrton and contributors.

Choose **TailRemote-windows-arm64-setup.exe** to install, or extract **TailRemote-windows-arm64.zip** and run **TailRemote.exe**. Both are unsigned community builds. Windows may show a publisher warning. Verify downloads against SHA256SUMS.txt.

The ARM64 build targets the ARM64 update channel and optional display driver. Get new community versions from [this repository](https://github.com/{repo}/releases). Hardware encoding depends on your GPU and driver.

[Upstream commit](https://github.com/{UPSTREAM}/commit/{sha}) · [Packaging scripts](https://github.com/{repo}/tree/{os.environ['GITHUB_SHA']}) · [Native build and tests](https://github.com/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']})

The **TailRemote-windows-arm64-source.zip** attachment contains the modified source, bundled dependency source, build scripts and license notices (AGPLv3).
"""
    pages = api(f"repos/{repo}/releases?per_page=100", "--paginate", "--slurp")
    matches = [item for page in pages for item in page if item["tag_name"] == tag]
    if any(not item["draft"] for item in matches):
        print("Already published", tag)
        return
    if matches:
        draft, = matches
        if draft["name"] != title or draft["author"]["login"] != "github-actions[bot]":
            raise RuntimeError("A manually created draft already exists for this tag")
        if any(asset["name"] not in ASSETS for asset in draft["assets"]):
            raise ValueError("Unexpected draft assets")
    else:
        subprocess.run(["gh", "release", "create", tag, "--draft", "--target", os.environ["GITHUB_SHA"],
                        "--title", title, "--notes", notes], check=True)
    subprocess.run(["gh", "release", "upload", tag, *map(str, sorted(assets.iterdir())), "--clobber"], check=True)
    subprocess.run(["gh", "release", "edit", tag, "--draft=false", "--notes", notes,
                    "--target", os.environ["GITHUB_SHA"], "--prerelease=" + str(info["prerelease"]).lower(),
                    "--latest=" + str(latest).lower()], check=True)


if __name__ == "__main__":
    main()
