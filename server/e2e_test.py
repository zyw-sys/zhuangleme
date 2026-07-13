"""端到端：搜索 -> 选版本 -> 生成方案 -> 查看方案"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method: str, path: str, body: dict | None = None, headers: dict | None = None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    print("1) health")
    h = call("GET", "/api/health")
    print("   ", h)

    print("2) parse: 我想装MySql")
    parsed = call("POST", "/api/parse", {"query": "我想装MySql"})
    sw = parsed["software"]
    print("   software:", sw["display_name"], "id=", sw["id"])
    print("   versions:", [v["version"] for v in parsed["versions"][:5]], "source=", parsed["versions"][0]["source"] if parsed["versions"] else None)
    ver = parsed["default_version"] or "latest"
    plat = "windows"

    print("3) generate plan", sw["display_name"], ver, plat)
    plan = call(
        "POST",
        "/api/plans/generate",
        {"software_id": sw["id"], "version": ver, "platform": plat, "force": True},
    )
    print("   plan id=", plan["id"], "script_type=", plan["script_type"])
    print("   markdown chars=", len(plan["markdown"]))
    print("   script chars=", len(plan.get("script_content") or ""))
    assert plan["markdown"], "markdown empty"
    assert "安装" in plan["markdown"] or "下载" in plan["markdown"]

    print("4) get plan")
    got = call("GET", f"/api/plans/{plan['id']}")
    assert got["id"] == plan["id"]

    print("5) feedback valid")
    fb = call("POST", f"/api/plans/{plan['id']}/feedback", {"rating": "valid", "comment": "e2e ok", "platform": plat})
    print("   feedback id=", fb["id"])

    print("6) Node.js official-ish flow")
    p2 = call("POST", "/api/parse", {"query": "Node.js"})
    plan2 = call(
        "POST",
        "/api/plans/generate",
        {
            "software_id": p2["software"]["id"],
            "version": p2["default_version"] or "latest",
            "platform": "windows",
            "force": True,
        },
    )
    assert plan2["script_content"] or plan2["script_type"] == "link"
    print("   node plan ok, script_type=", plan2["script_type"])

    print("7) VS Code official link")
    p3 = call("POST", "/api/parse", {"query": "VS Code"})
    plan3 = call(
        "POST",
        "/api/plans/generate",
        {
            "software_id": p3["software"]["id"],
            "version": p3["default_version"] or "latest",
            "platform": "windows",
            "force": True,
        },
    )
    print("   vscode script_type=", plan3["script_type"], "link=", plan3.get("official_link"))
    assert plan3["script_type"] == "link" or "code.visualstudio.com" in (plan3.get("official_link") or plan3["markdown"])

    print("8) admin login + stats")
    login = call("POST", "/api/admin/login", {"password": "zhuangleme2026"})
    token = login["token"]
    stats = call("GET", "/api/admin/stats", headers={"Authorization": f"Bearer {token}"})
    print("   stats rows=", len(stats))

    print("\nE2E PASSED 今天你装了吗？")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.URLError as e:
        print("SERVER DOWN:", e, file=sys.stderr)
        raise SystemExit(1)
    except Exception as e:
        print("E2E FAILED:", e, file=sys.stderr)
        raise SystemExit(1)
