"""Push all git-tracked files to GitHub via REST API (requires GITHUB_TOKEN with repo scope)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

OWNER = os.environ.get("GITHUB_OWNER", "zyw-sys")
REPO = os.environ.get("GITHUB_REPO", "zhuangleme")
BRANCH = os.environ.get("GITHUB_BRANCH", "main")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def api(method: str, path: str, data: dict | None = None):
    url = f"https://api.github.com{path}"
    body = None if data is None else json.dumps(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "zhuangleme-push",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw else {}


def main() -> int:
    if not TOKEN:
        print("ERROR: set GITHUB_TOKEN or GH_TOKEN (repo scope)", file=sys.stderr)
        return 1

    files = []
    for path in subprocess.check_output(["git", "ls-files"], text=True).strip().splitlines():
        with open(path, encoding="utf-8") as f:
            files.append({"path": path, "content": f.read()})

    print(f"Pushing {len(files)} files to {OWNER}/{REPO}...")
    result = api(
        "PUT",
        f"/repos/{OWNER}/{REPO}/contents/",
        {
            "branch": BRANCH,
            "message": "Initial open-source release of zhuangleme (装了吗)",
            "files": files,
        },
    )
    print("OK", result.get("commit", {}).get("html_url") or result)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode("utf-8", "ignore")[:800], file=sys.stderr)
        raise SystemExit(1)
