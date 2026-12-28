# TailRemote for Windows 11 on Arm

[![Follow TailRemote releases](https://github.com/skyzea1/tailremote-windows-arm64/actions/workflows/sync.yml/badge.svg)](https://github.com/skyzea1/tailremote-windows-arm64/actions/workflows/sync.yml)

Unofficial **native ARM64** packages of the [TailRemote host](https://github.com/LewisOrton/tailremote) by LewisOrton and contributors. The host runs on the Windows PC you want to control. Connect from the viewer in a browser using the [upstream instructions](https://github.com/LewisOrton/tailremote#quick-start).

## Download

| [Latest stable release](https://github.com/skyzea1/tailremote-windows-arm64/releases/latest) | How to use it |
| --- | --- |
| [Windows 11 ARM64 installer](https://github.com/skyzea1/tailremote-windows-arm64/releases/latest/download/TailRemote-windows-arm64-setup.exe) | Run the setup program to install TailRemote. |
| [Portable ZIP](https://github.com/skyzea1/tailremote-windows-arm64/releases/latest/download/TailRemote-windows-arm64.zip) | Extract the entire ZIP and launch **TailRemote.exe**. Keep the Web folder beside it. |
| [SHA-256 checksums](https://github.com/skyzea1/tailremote-windows-arm64/releases/latest/download/SHA256SUMS.txt) | Compare the matching line with the output of `Get-FileHash .\TailRemote-windows-arm64.zip -Algorithm SHA256` for the portable build. |
| [Corresponding source](https://github.com/skyzea1/tailremote-windows-arm64/releases/latest/download/TailRemote-windows-arm64-source.zip) | Includes the modified upstream tree, Mbed TLS source archive and packaging scripts. |

These community packages are **unsigned**. Windows may show an unknown publisher warning. Check the repository, release, and checksum before running a download. Use [Releases](https://github.com/skyzea1/tailremote-windows-arm64/releases) for upgrades and prereleases. The in-app updater looks for upstream ARM64 entries so it won't install the x64 build. It does not track community packages here.

## What changes on Arm

* The Windows host, CLI launcher, installer and Mbed TLS libraries target ARM64 through MSVC and CMake.
* The optional virtual display download uses the [vendor's ARM64 driver](https://github.com/VirtualDrivers/Virtual-Display-Driver/releases/tag/26.12.3), with a pinned SHA-256 digest and the upstream Windows signature checks. The driver is separate from the release packages.
* The web viewer includes a source link in its settings panel. See [port.py](port.py) for the modifications.

GitHub Actions runs the Windows tests on **windows-11-arm**, inspects the machine type of all three executables, runs the extracted launcher and host with `--help`, and compares the decoded installer payload to the portable files. Physical display capture, hardware encoding, driver installation and live remote sessions still need verification on your device.

## How releases work

[Follow TailRemote releases](https://github.com/skyzea1/tailremote-windows-arm64/actions/workflows/sync.yml) checks every three hours at minute 23 UTC. GitHub may delay scheduled runs. It checks every published upstream release starting with **v2.5.1** and builds missing tags, including prereleases. Each tag is pinned to its upstream commit. An isolated read-only job builds and tests the code. A separate Linux job checks the tag again and publishes the release with SHA-256 checksums. Published tags are skipped. If a build fails, the next poll tries again.

Use **Actions → Follow TailRemote releases → Run workflow** with an empty tag to catch up, or supply a specific published tag. The port stops if an expected upstream file layout or pinned driver changes. Review the failing log and adapt [port.py](port.py) before retrying that tag. Older releases may use incompatible layouts. Select **Watch → Custom → Releases** to get GitHub release notifications.

[releases.json](releases.json) lists versioned download URLs, file sizes and GitHub-reported SHA-256 digests. Actions checks that each package has its installer, portable archive, source archive and checksum file after publication and on the first of each month. The index records the month of the last check.

[Open a Codespace](https://codespaces.new/skyzea1/tailremote-windows-arm64) to work on the release scripts. Its creation runs `python3 -m unittest -v test_discover`. To reproduce a build, use the packaging commit and upstream commit listed on its release. The [package workflow](.github/workflows/package.yml) checks out that upstream SHA into `upstream/`, runs [build.ps1](build.ps1) with the release tag and verifies the output using [verify.py](verify.py). The source ZIP already has the patch applied in `TailRemote/`. Its `packaging/` directory contains the matching automation.

## License and credits

TailRemote is developed by [LewisOrton and contributors](https://github.com/LewisOrton/tailremote). This independent port and its scripts are distributed under the [GNU Affero General Public License v3](LICENSE). Each package includes the upstream license and third-party notices. For the exact source of a specific build, download **TailRemote-windows-arm64-source.zip** from that release.
