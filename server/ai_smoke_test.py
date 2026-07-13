"""若已配置 AI_API_KEY，则实测 AI 生成方案；否则跳过并说明原因。"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import get_settings
from services import ai as ai_service
from services.templates import build_template_plan


async def main():
    s = get_settings()
    print("AI_BASE_URL=", s.ai_base_url)
    print("AI_MODEL=", s.ai_model)
    print("AI_API_KEY=", ("***" + s.ai_api_key[-6:]) if s.ai_api_key else "(empty)")

    if not s.ai_api_key:
        print("SKIP: ~/.claude/settings.json 未配置 ANTHROPIC_AUTH_TOKEN")
        print("模板回退样例预览：")
        md = build_template_plan(
            display_name="Git",
            name="Git",
            version="2.48.1",
            platform="windows",
            is_official_download=False,
        )
        print(md[:400], "...")
        return 0

    print("调用 AI 解析…")
    parsed = await ai_service.parse_software_query("我想装 Git")
    print("parse=", parsed)

    print("调用 AI 生成方案…")
    md = await ai_service.generate_install_plan(
        display_name=parsed.get("display_name") or "Git",
        name=parsed.get("name") or "Git",
        version="2.48.1",
        platform="windows",
        is_official_download=False,
        official_url="",
    )
    print("markdown length=", len(md))
    print(md[:500])
    print("AI TEST PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
