from __future__ import annotations

import sys
from pathlib import Path

# 保证以 server 目录为模块根
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api import router
from config import get_settings
from database import init_db
from seed import seed_preset_software
from setup_env import load_claude_env, write_env

# 启动时尝试同步 Claude 配置
try:
    write_env(load_claude_env())
except Exception as e:
    print(f"[warn] setup_env failed: {e}")

settings = get_settings()
app = FastAPI(title="装了吗 API", version="1.0.0", description="今天你装了吗？")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.on_event("startup")
def on_startup():
    init_db()
    n = seed_preset_software()
    print(f"[seed] 预置软件新增 {n} 个 — 今天你装了吗？")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=settings.host, port=settings.port, reload=True)
