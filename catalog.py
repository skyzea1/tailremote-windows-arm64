"""Refresh a machine-readable release index after publication and once a month."""
import base64
from datetime import datetime, timezone
import json
import os
import re
import subprocess
from discover import api, ASSETS, releases, TAG, UPSTREAM

repo = os.environ["GITHUB_REPOSITORY"]
stable = api(f"repos/{repo}/releases/latest")["tag_name"]
index = {"upstream": UPSTREAM, "latest": stable,
         "checked_utc": datetime.now(timezone.utc).strftime("%Y-%m"), "releases": {}}
for release in releases(repo):
    tag = release["tag_name"]
    if not TAG.fullmatch(tag):
        continue
    files = {}
    for asset in release["assets"]:
        name = asset["name"]
        if name not in ASSETS:
            continue
        digest = asset.get("digest") or ""
        if asset["state"] != "uploaded" or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
            raise ValueError(f"Missing asset or checksum for {tag}/{name}")
        files[name] = {"sha256": digest[7:], "bytes": asset["size"], "url": asset["browser_download_url"]}
    if files.keys() != ASSETS:
        raise ValueError(f"Check incomplete release {tag}")
    index["releases"][tag] = {"prerelease": release["prerelease"], "url": release["html_url"], "assets": files}

endpoint = f"repos/{repo}/contents/releases.json"
previous = next((f for f in api(f"repos/{repo}/contents") if f["name"] == "releases.json"), None)
content = (json.dumps(index, sort_keys=True, indent=2) + "\n").encode()
body = dict(message="Refresh verified ARM64 download links and digests", content=base64.b64encode(content).decode())
if previous:
    old = api(endpoint)
    if old["sha"] != previous["sha"]:
        raise RuntimeError("Index changed during refresh")
    if base64.b64decode(old["content"]) == content:
        print("Index is current")
        raise SystemExit()
    body["sha"] = previous["sha"]
subprocess.run(["gh", "api", "-X", "PUT", endpoint, "--input", "-", "--silent"],
               input=json.dumps(body).encode(), check=True)
