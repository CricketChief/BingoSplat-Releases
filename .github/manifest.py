"""Build the public update feed from paginated GitHub Releases JSON."""
import json
import re
import sys

REPO = "CricketChief/BingoSplat-Releases"
VERSION = re.compile(r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")
INSTALLERS = {
    "macos-aarch64": re.compile(r"bingosplat[-_. ].*?\b(?:arm64|aarch64|universal)\.dmg$", re.I),
    "windows-x86_64": re.compile(r"bingosplat[-_. ].*?\b(?:x64|x86-64|amd64)(?:[-.][a-z0-9_-]+)*\.(?:exe|msi)$", re.I),
}


def build(pages):
    releases, versions = {}, {}
    for page in pages:
        for item in page:
            tag = item["tag_name"]
            match = VERSION.fullmatch(tag)
            if not match or item["draft"] or item["prerelease"] or not item["published_at"]:
                continue
            version = tuple(map(int, match.groups()))
            assets = [a["name"].replace("_", "-") for a in item["assets"]
                      if a["state"] == "uploaded" and a["size"] > 0]
            for platform, pattern in INSTALLERS.items():
                if version <= versions.get(platform, ()) or not any(map(pattern.fullmatch, assets)):
                    continue
                notes = [line.strip().removeprefix("- ") for line in (item["body"] or "").splitlines() if line.strip()]
                releases[platform] = {
                    "version": tag,
                    "publishedAt": item["published_at"],
                    "notes": {"zh-CN": [line[:280] for line in notes[:12]], "en": []},
                    "downloads": {"github": f"https://github.com/{REPO}/releases/tag/{tag}"},
                }
                versions[platform] = version
    return {"schemaVersion": 1, "releases": dict(sorted(releases.items()))}


if __name__ == "__main__":
    output = json.dumps(build(json.load(sys.stdin)), ensure_ascii=False, indent=2) + "\n"
    if len(output.encode()) > 65536:
        raise ValueError("Manifest exceeds client limit")
    sys.stdout.write(output)
