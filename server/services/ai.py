from __future__ import annotations

import json
import re
from typing import Any, Optional

import httpx

from config import get_settings


class AIError(Exception):
    pass


def _normalize_base_url(url: str) -> str:
    url = (url or "").rstrip("/")
    if not url:
        return "https://api.anthropic.com/v1"
    # OpenAI-compatible: ensure /v1 for chat/completions
    if url.endswith("/v1"):
        return url
    if "/anthropic" in url or "api.anthropic.com" in url:
        return url if url.endswith("/v1") else f"{url}/v1"
    return f"{url}/v1" if not url.endswith("/v1") else url


async def chat_completion(
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.3,
    max_tokens: int = 4096,
    response_json: bool = False,
) -> str:
    settings = get_settings()
    if not settings.ai_api_key:
        raise AIError("AI_API_KEY 未配置，请运行 setup_env.py 并从 ~/.claude/settings.json 同步")

    base = _normalize_base_url(settings.ai_base_url)
    url = f"{base}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.ai_api_key}",
        "Content-Type": "application/json",
        # 部分 Anthropic 兼容网关需要这些头
        "x-api-key": settings.ai_api_key,
        "anthropic-version": "2023-06-01",
    }
    payload: dict[str, Any] = {
        "model": settings.ai_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if response_json:
        payload["response_format"] = {"type": "json_object"}

    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code >= 400:
            raise AIError(f"AI 请求失败 [{resp.status_code}]: {resp.text[:500]}")
        data = resp.json()
        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise AIError(f"AI 响应格式异常: {data}") from e


def extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}|\[[\s\S]*\]", text)
        if m:
            return json.loads(m.group(0))
        raise


PARSE_SYSTEM = """你是「装了吗」助手，帮同学从自然语言里提炼要安装的开发软件名称。
只返回 JSON：{"name":"规范英文名","display_name":"展示名","category":"类别","source_type":"npm|pypi|github|maven|official|other","source_id":"包名或owner/repo","is_official_download":false,"official_url":""}
规则：
- name 用常见英文名，如 MySQL、Node.js、Python、Java、Git、Maven、Redis、Docker、Go、Rust、VS Code
- 若是 GUI IDE/编辑器（VS Code、IntelliJ IDEA、PyCharm 等），is_official_download=true 并填官方下载页
- 不要推荐学习资源，不要多余介绍
"""

PLAN_SYSTEM = """你是「装了吗」安装方案生成器。产品口号：今天你装了吗？
为目标软件生成完整 Markdown 安装方案，专注安装本身。

硬性要求：
1. 禁止推荐学习资源、教程、书籍；禁止对软件做多余产品介绍
2. 若 is_official_download=true（如 VS Code、IDEA）：只给官方下载链接与简要安装步骤，不要给一键安装脚本
3. 否则必须提供一键安装脚本：
   - Windows → PowerShell（```powershell）
   - macOS/Linux → Bash（```bash）
4. 脚本必须含：中文注释、环境变量配置（如需要）、安装验证命令、常见问题处理
5. Markdown 结构建议：
   ## 安装方案：{软件} {版本}（{平台}）
   ## 运行说明
   ## 一键安装脚本 / 官方下载
   ## 安装验证
   ## 执行后建议（仅环境相关，如重启终端）
6. 脚本要靠谱，优先用官方包管理器：winget/choco/scoop（Win）、brew（Mac）、apt/yum（Linux）
7. 只输出 Markdown，不要包裹在外层 JSON
"""


async def parse_software_query(query: str) -> dict[str, Any]:
    content = await chat_completion(
        [
            {"role": "system", "content": PARSE_SYSTEM},
            {"role": "user", "content": f"用户输入：{query}"},
        ],
        temperature=0.1,
        max_tokens=512,
        response_json=True,
    )
    data = extract_json(content)
    if not data.get("name"):
        raise AIError("无法从输入中识别软件名称")
    return data


async def generate_install_plan(
    *,
    display_name: str,
    name: str,
    version: str,
    platform: str,
    is_official_download: bool,
    official_url: str = "",
) -> str:
    platform_label = {"windows": "Windows", "macos": "macOS", "linux": "Linux"}.get(platform, platform)
    user = (
        f"软件：{display_name}（{name}）\n"
        f"版本：{version}\n"
        f"平台：{platform_label}\n"
        f"is_official_download：{is_official_download}\n"
        f"official_url：{official_url or '无'}\n"
        f"请生成完整 Markdown 安装方案。"
    )
    return await chat_completion(
        [
            {"role": "system", "content": PLAN_SYSTEM},
            {"role": "user", "content": user},
        ],
        temperature=0.25,
        max_tokens=4096,
    )


async def suggest_versions(name: str, platform: str, limit: int = 8) -> list[str]:
    content = await chat_completion(
        [
            {
                "role": "system",
                "content": "返回 JSON：{\"versions\":[\"x.y.z\",...]}，给出该软件在该平台常见稳定版本，最新稳定版放第一，最多8个。不要解释。",
            },
            {"role": "user", "content": f"软件：{name}，平台：{platform}，数量：{limit}"},
        ],
        temperature=0.1,
        max_tokens=400,
        response_json=True,
    )
    data = extract_json(content)
    versions = data.get("versions") or []
    return [str(v) for v in versions][:limit]


def extract_script_from_markdown(markdown: str, platform: str) -> tuple[str, str, str]:
    """返回 (script_type, script_content, official_link)"""
    link = ""
    link_match = re.search(r"https?://[^\s\)]+", markdown)
    if link_match:
        link = link_match.group(0).rstrip(".,;")

    if platform == "windows":
        m = re.search(r"```powershell\s*([\s\S]*?)```", markdown, re.I)
        if m:
            return "powershell", m.group(1).strip(), link
        m = re.search(r"```(?:pwsh|ps1)\s*([\s\S]*?)```", markdown, re.I)
        if m:
            return "powershell", m.group(1).strip(), link
    else:
        m = re.search(r"```(?:bash|sh|zsh)\s*([\s\S]*?)```", markdown, re.I)
        if m:
            return "bash", m.group(1).strip(), link

    # 官方下载型
    if re.search(r"官方|下载页|download", markdown, re.I) and link:
        return "link", "", link

    return ("powershell" if platform == "windows" else "bash"), "", link
