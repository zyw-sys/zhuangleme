# 装了吗

> **今天你装了吗？** —— 帮学编程的同学一键安装开发环境的轻松小工具。

## 架构

| 目录 | 说明 |
|------|------|
| `server/` | Python FastAPI + SQLite，AI 方案生成、版本源、反馈与统计 |
| `desktop/` | Electron + React 用户端（一键安装） |
| `admin/` | Web 管理后台（方案 / 反馈 / 统计） |

## 快速开始

### 1. 配置 AI（OpenAI 兼容）

把 Claude Code 的凭证写入 `~/.claude/settings.json`：

```json
{
  "env": {
    "ANTHROPIC_AUTH_TOKEN": "你的token",
    "ANTHROPIC_BASE_URL": "https://你的网关/v1"
  }
}
```

然后：

```bash
cd server
python setup_env.py   # 同步到 server/.env
pip install -r requirements.txt
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

未配置 AI 时，服务端会使用内置靠谱模板生成安装方案。

默认管理员密码：`zhuangleme2026`（可在 `.env` 修改 `ADMIN_PASSWORD`）

### 2. 管理后台

```bash
cd admin
npm install
npm run dev
```

打开 http://127.0.0.1:5173

### 3. 桌面端

```bash
cd desktop
npm install
npm run dev
```

或仅预览 UI：`npm run dev:web` → http://127.0.0.1:5174

## 核心流程

1. 输入「我想装 MySQL」→ 识别软件  
2. 选版本 / 平台（默认本机平台 + 最新稳定版）  
3. AI（或模板）生成 Markdown 安装方案  
4. 复制脚本，或「一键安装」（Windows PowerShell / macOS Bash）  
5. 标记有效/无效并反馈  

## 版本获取策略

缓存 → npm / PyPI / GitHub Releases / Maven Central → AI 兜底
