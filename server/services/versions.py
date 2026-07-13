from __future__ import annotations

import re
from typing import Optional

import httpx

from services import ai as ai_service


def _clean_versions(raw: list[str], limit: int = 12) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for v in raw:
        v = str(v).lstrip("vV").strip()
        if not v or v in seen:
            continue
        # 过滤明显预发布（除非几乎没版本）
        seen.add(v)
        out.append(v)
        if len(out) >= limit:
            break
    return out


async def fetch_npm_versions(package: str, limit: int = 12) -> list[str]:
    url = f"https://registry.npmjs.org/{package}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url)
        if r.status_code != 200:
            return []
        data = r.json()
        versions = list(data.get("versions", {}).keys())
        versions.sort(key=lambda x: [int(p) if p.isdigit() else 0 for p in re.split(r"[^\d]+", x)], reverse=True)
        latest = (data.get("dist-tags") or {}).get("latest")
        ordered = ([latest] if latest else []) + [v for v in reversed(versions) if v != latest]
        # npm versions keys are ascending usually — prefer dist-tags + recent
        all_vers = list(data.get("versions", {}).keys())
        # take last N stable-ish
        stable = [v for v in all_vers if "alpha" not in v and "beta" not in v and "rc" not in v]
        stable = list(reversed(stable[-limit * 2 :]))
        if latest and latest in stable:
            stable.remove(latest)
            stable.insert(0, latest)
        elif latest:
            stable.insert(0, latest)
        return _clean_versions(stable, limit)


async def fetch_pypi_versions(package: str, limit: int = 12) -> list[str]:
    url = f"https://pypi.org/pypi/{package}/json"
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url)
        if r.status_code != 200:
            return []
        data = r.json()
        releases = data.get("releases") or {}
        vers = list(releases.keys())
        vers = [v for v in vers if re.match(r"^\d", v) and "a" not in v.lower() and "b" not in v.lower() and "rc" not in v.lower()]
        vers.sort(key=lambda x: [int(p) if p.isdigit() else 0 for p in re.split(r"[^\d]+", x)])
        vers = list(reversed(vers))
        info_ver = (data.get("info") or {}).get("version")
        if info_ver and info_ver in vers:
            vers.remove(info_ver)
            vers.insert(0, info_ver)
        elif info_ver:
            vers.insert(0, info_ver)
        return _clean_versions(vers, limit)


async def fetch_github_releases(repo: str, limit: int = 12) -> list[str]:
    # repo: owner/name
    url = f"https://api.github.com/repos/{repo}/releases"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "zhuangleme"}
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, headers=headers, params={"per_page": limit})
        if r.status_code != 200:
            # fallback tags
            t = await client.get(
                f"https://api.github.com/repos/{repo}/tags",
                headers=headers,
                params={"per_page": limit},
            )
            if t.status_code != 200:
                return []
            return _clean_versions([i.get("name", "") for i in t.json()], limit)
        items = r.json()
        vers = []
        for it in items:
            if it.get("prerelease") or it.get("draft"):
                continue
            tag = it.get("tag_name") or it.get("name") or ""
            vers.append(tag)
        return _clean_versions(vers, limit)


async def fetch_maven_versions(group_artifact: str, limit: int = 12) -> list[str]:
    # group_artifact: groupId:artifactId  or g:a
    if ":" not in group_artifact:
        return []
    group, artifact = group_artifact.split(":", 1)
    q = f"g:{group} AND a:{artifact}"
    url = "https://search.maven.org/solrsearch/select"
    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(url, params={"q": q, "rows": 1, "wt": "json", "core": "gav"})
        if r.status_code != 200:
            return []
        docs = ((r.json().get("response") or {}).get("docs")) or []
        if not docs:
            # try latest version only endpoint style
            r2 = await client.get(
                url,
                params={"q": q, "rows": limit, "wt": "json"},
            )
            docs = ((r2.json().get("response") or {}).get("docs")) or []
            vers = [d.get("latestVersion") or d.get("v") for d in docs if d.get("latestVersion") or d.get("v")]
            return _clean_versions([v for v in vers if v], limit)
        latest = docs[0].get("latestVersion")
        return _clean_versions([latest] if latest else [], limit)


DEFAULT_VERSIONS: dict[str, list[str]] = {
    "MySQL": ["8.4.5", "8.0.41", "5.7.44"],
    "Node.js": ["22.14.0", "20.18.3", "18.20.6"],
    "Python": ["3.13.2", "3.12.9", "3.11.11"],
    "Java": ["21.0.6", "17.0.14", "11.0.26"],
    "Git": ["2.48.1", "2.47.2"],
    "Maven": ["3.9.9", "3.8.8"],
    "Redis": ["7.4.2", "7.2.7", "6.2.17"],
    "Docker": ["4.39.0", "4.38.0"],
    "Go": ["1.24.1", "1.23.7", "1.22.12"],
    "Rust": ["1.85.0", "1.84.1"],
    "VS Code": ["1.98.2", "1.97.2"],
    "IntelliJ IDEA": ["2024.3.5", "2024.2.5"],
}


async def resolve_versions(
    *,
    source_type: str,
    source_id: str,
    name: str,
    platform: str,
    cached: Optional[list[str]] = None,
) -> tuple[list[str], str]:
    """返回 (versions, source)"""
    if cached and cached != ["latest"]:
        return cached, "cache"

    versions: list[str] = []
    source = "none"
    sid = source_id or name

    try:
        if source_type == "npm":
            versions = await fetch_npm_versions(sid.lower().replace(" ", "-"))
            source = "npm"
        elif source_type == "pypi":
            versions = await fetch_pypi_versions(sid.lower().replace(" ", "-"))
            source = "pypi"
        elif source_type == "github":
            versions = await fetch_github_releases(sid)
            source = "github"
        elif source_type == "maven":
            versions = await fetch_maven_versions(sid)
            source = "maven"
    except Exception:
        versions = []

    if versions:
        return versions, source

    # AI fallback
    try:
        versions = await ai_service.suggest_versions(name, platform)
        return versions, "ai"
    except Exception:
        pass

    defaults = DEFAULT_VERSIONS.get(name) or DEFAULT_VERSIONS.get(name.replace(" ", ""))
    if defaults:
        return defaults, "default"
    return ["latest"], "fallback"
