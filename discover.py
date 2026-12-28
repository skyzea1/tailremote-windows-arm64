"""Plan all missing releases since the first supported tag using GitHub's API."""
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

UPSTREAM = "LewisOrton/tailremote"
START = "2026-12-26T20:49:43Z"  # publication time of v2.5.1
TAG = re.compile(r"v?\d+\.\d+\.\d+(?:[-+][a-zA-Z0-9.+-]+)?")
ASSETS = {"TailRemote-windows-arm64" + ext for ext in (".zip", "-setup.exe", "-source.zip")} | {"SHA256SUMS.txt"}


def api(endpoint, *args):
    return json.loads(subprocess.check_output(["gh", "api", endpoint, *args]))


def releases(repo):
    pages = api(f"repos/{repo}/releases?per_page=100", "--paginate", "--slurp")
    return [item for page in pages for item in page if not item["draft"]]


def candidates(upstream, local, requested=""):
    done = {item["tag_name"] for item in local if not item["draft"]}
    eligible = [item for item in upstream if not item["draft"] and
                (item["tag_name"] == requested if requested else item["published_at"] >= START)]
    if requested and not eligible:
        raise ValueError("Choose a published upstream release")
    result = []
    for release in sorted(eligible, key=lambda item: item["published_at"]):
        tag = release["tag_name"]
        if tag in done:
            continue
        if not TAG.fullmatch(tag):
            print(f"::warning::Unsupported version syntax for upstream release ID {release['id']}")
            continue
        result.append({"tag": tag, "prerelease": release["prerelease"]})
    return result


def main():
    target = os.environ["GITHUB_REPOSITORY"]
    plan = candidates(releases(UPSTREAM), releases(target), os.getenv("REQUESTED", ""))
    # Bound runner use on a long backlog. The next poll picks up outstanding tags.
    for entry in plan[:12]:
        ref = quote(entry["tag"], safe="")
        sha = api(f"repos/{UPSTREAM}/commits/refs/tags/{ref}")["sha"]
        if not re.fullmatch("[0-9a-f]{40}", sha):
            raise ValueError("Invalid upstream commit")
        entry["sha"] = sha
    result = json.dumps(plan[:12], separators=(",", ":"))
    print("Pending releases", result)
    if "GITHUB_OUTPUT" in os.environ:
        with Path(os.environ["GITHUB_OUTPUT"]).open("a") as outputs:
            print("plan=" + result, file=outputs)


if __name__ == "__main__":
    main()
