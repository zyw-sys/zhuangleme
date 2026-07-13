"""当 AI API 未配置或失败时，生成靠谱的模板安装方案。"""
from __future__ import annotations


def _ps_header(name: str, version: str) -> str:
    return f"""# ========================================
# 「装了吗」一键安装脚本 — {name} {version}
# 平台：Windows / PowerShell
# 口号：今天你装了吗？
# ========================================
$ErrorActionPreference = "Stop"
Write-Host "==> 开始安装 {name} {version}" -ForegroundColor Cyan
"""


def _bash_header(name: str, version: str, platform: str) -> str:
    return f"""#!/usr/bin/env bash
# ========================================
# 「装了吗」一键安装脚本 — {name} {version}
# 平台：{platform} / Bash
# 口号：今天你装了吗？
# ========================================
set -euo pipefail
echo "==> 开始安装 {name} {version}"
"""


TEMPLATES: dict[str, dict] = {
    "Node.js": {
        "windows": lambda v: _ps_header("Node.js", v)
        + f"""
# 优先使用 winget（Windows 10/11 自带）
if (Get-Command winget -ErrorAction SilentlyContinue) {{
  winget install -e --id OpenJS.NodeJS.LTS --accept-package-agreements --accept-source-agreements
}} elseif (Get-Command choco -ErrorAction SilentlyContinue) {{
  choco install nodejs-lts -y --version={v.lstrip('v')}
}} else {{
  Write-Host "未找到 winget/choco，请打开 https://nodejs.org/ 手动安装" -ForegroundColor Yellow
  exit 1
}}

# 刷新当前会话 PATH（常见问题：装完仍提示找不到 node）
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")

# 安装验证
node -v
npm -v
Write-Host "==> Node.js 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Node.js", v, plat)
        + f"""
if command -v brew >/dev/null 2>&1; then
  brew install node@{v.split('.')[0]} || brew install node
elif command -v apt-get >/dev/null 2>&1; then
  curl -fsSL https://deb.nodesource.com/setup_lts.x | sudo -E bash -
  sudo apt-get install -y nodejs
else
  echo "请访问 https://nodejs.org/ 手动安装"
  exit 1
fi

# 验证
node -v
npm -v
echo "==> Node.js 安装完成"
""",
    },
    "Python": {
        "windows": lambda v: _ps_header("Python", v)
        + f"""
if (Get-Command winget -ErrorAction SilentlyContinue) {{
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
}} elseif (Get-Command choco -ErrorAction SilentlyContinue) {{
  choco install python -y
}} else {{
  Write-Host "请打开 https://www.python.org/downloads/ 安装，并勾选 Add python.exe to PATH" -ForegroundColor Yellow
  exit 1
}}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
python --version
pip --version
Write-Host "==> Python 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Python", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install python
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y python3 python3-pip python3-venv
else
  echo "请访问 https://www.python.org/downloads/ 手动安装"
  exit 1
fi
python3 --version
pip3 --version
echo "==> Python 安装完成"
""",
    },
    "Git": {
        "windows": lambda v: _ps_header("Git", v)
        + """
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id Git.Git --accept-package-agreements --accept-source-agreements
} elseif (Get-Command choco -ErrorAction SilentlyContinue) {
  choco install git -y
} else {
  Write-Host "请打开 https://git-scm.com/download/win" -ForegroundColor Yellow
  exit 1
}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
git --version
Write-Host "==> Git 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Git", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install git
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update && sudo apt-get install -y git
else
  echo "请使用系统包管理器安装 git"
  exit 1
fi
git --version
echo "==> Git 安装完成"
""",
    },
    "Go": {
        "windows": lambda v: _ps_header("Go", v)
        + """
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id GoLang.Go --accept-package-agreements --accept-source-agreements
} else {
  Write-Host "请打开 https://go.dev/dl/" -ForegroundColor Yellow
  exit 1
}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
# GOPATH 建议（可选）
if (-not $env:GOPATH) { [Environment]::SetEnvironmentVariable("GOPATH", "$env:USERPROFILE\\go", "User") }
go version
Write-Host "==> Go 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Go", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install go
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update && sudo apt-get install -y golang-go
else
  echo "请访问 https://go.dev/dl/"
  exit 1
fi
# 环境变量
grep -q 'GOPATH' ~/.bashrc 2>/dev/null || echo 'export GOPATH=$HOME/go' >> ~/.bashrc
go version
echo "==> Go 安装完成"
""",
    },
    "Rust": {
        "windows": lambda v: _ps_header("Rust", v)
        + """
# 官方 rustup（推荐）
if (-not (Get-Command rustup -ErrorAction SilentlyContinue)) {
  Invoke-WebRequest https://win.rustup.rs/x86_64 -OutFile "$env:TEMP\\rustup-init.exe"
  & "$env:TEMP\\rustup-init.exe" -y
}
$env:Path = "$env:USERPROFILE\\.cargo\\bin;" + [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
rustc --version
cargo --version
Write-Host "==> Rust 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Rust", v, plat)
        + """
if ! command -v rustup >/dev/null 2>&1; then
  curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y
  source "$HOME/.cargo/env"
fi
rustc --version
cargo --version
echo "==> Rust 安装完成"
""",
    },
    "Docker": {
        "windows": lambda v: _ps_header("Docker", v)
        + """
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id Docker.DockerDesktop --accept-package-agreements --accept-source-agreements
} else {
  Write-Host "请打开 https://docs.docker.com/desktop/setup/install/windows-install/" -ForegroundColor Yellow
  exit 1
}
Write-Host "请启动 Docker Desktop 后执行: docker version" -ForegroundColor Yellow
Write-Host "==> Docker Desktop 安装流程已触发" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Docker", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install --cask docker
  echo "请从「应用程序」启动 Docker，然后执行 docker version"
else
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER" || true
  echo "重新登录后再试 docker version（常见问题：权限不足）"
fi
echo "==> Docker 安装步骤完成"
""",
    },
    "MySQL": {
        "windows": lambda v: _ps_header("MySQL", v)
        + """
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id Oracle.MySQL --accept-package-agreements --accept-source-agreements
} else {
  Write-Host "请打开 https://dev.mysql.com/downloads/installer/" -ForegroundColor Yellow
  exit 1
}
Write-Host "安装完成后验证: mysql --version" -ForegroundColor Yellow
Write-Host "==> MySQL 安装流程已触发" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("MySQL", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install mysql
  brew services start mysql
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y mysql-server
else
  echo "请访问 https://dev.mysql.com/downloads/mysql/"
  exit 1
fi
mysql --version || true
echo "==> MySQL 安装完成"
""",
    },
    "Java": {
        "windows": lambda v: _ps_header("Java (JDK)", v)
        + """
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id EclipseAdoptium.Temurin.17.JDK --accept-package-agreements --accept-source-agreements
} else {
  Write-Host "请打开 https://adoptium.net/" -ForegroundColor Yellow
  exit 1
}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
java -version
javac -version
Write-Host "==> JDK 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Java (JDK)", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install temurin@17 || brew install openjdk@17
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update && sudo apt-get install -y openjdk-17-jdk
else
  echo "请访问 https://adoptium.net/"
  exit 1
fi
java -version
javac -version
echo "==> JDK 安装完成"
""",
    },
    "Maven": {
        "windows": lambda v: _ps_header("Maven", v)
        + """
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id Apache.Maven --accept-package-agreements --accept-source-agreements
} elseif (Get-Command choco -ErrorAction SilentlyContinue) {
  choco install maven -y
} else {
  Write-Host "请打开 https://maven.apache.org/download.cgi" -ForegroundColor Yellow
  exit 1
}
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
mvn -v
Write-Host "==> Maven 安装完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Maven", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install maven
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update && sudo apt-get install -y maven
else
  echo "请访问 https://maven.apache.org/download.cgi"
  exit 1
fi
mvn -v
echo "==> Maven 安装完成"
""",
    },
    "Redis": {
        "windows": lambda v: _ps_header("Redis", v)
        + """
# Windows 推荐用 Memurai / Docker 运行 Redis
if (Get-Command winget -ErrorAction SilentlyContinue) {
  winget install -e --id Redis.Redis --accept-package-agreements --accept-source-agreements
} elseif (Get-Command docker -ErrorAction SilentlyContinue) {
  docker run -d --name redis -p 6379:6379 redis:latest
  Write-Host "已用 Docker 启动 redis:latest" -ForegroundColor Green
} else {
  Write-Host "Windows 建议用 Docker: docker run -d -p 6379:6379 redis" -ForegroundColor Yellow
  exit 1
}
Write-Host "==> Redis 安装流程完成" -ForegroundColor Green
""",
        "unix": lambda v, plat: _bash_header("Redis", v, plat)
        + """
if command -v brew >/dev/null 2>&1; then
  brew install redis
  brew services start redis
elif command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update && sudo apt-get install -y redis-server
  sudo systemctl enable --now redis-server || true
else
  echo "请访问 https://redis.io/download/"
  exit 1
fi
redis-cli ping || true
echo "==> Redis 安装完成"
""",
    },
}


def build_template_plan(
    *,
    display_name: str,
    name: str,
    version: str,
    platform: str,
    is_official_download: bool,
    official_url: str = "",
) -> str:
    platform_label = {"windows": "Windows", "macos": "macOS", "linux": "Linux"}.get(platform, platform)

    if is_official_download:
        url = official_url or "官方网站"
        return f"""## 安装方案：{display_name} {version}（{platform_label}）

> 今天你装了吗？这类软件请走官方安装包，不提供一键脚本。

## 官方下载

请打开官方下载页安装：

**{url}**

## 运行说明

1. 打开上方官方链接
2. 选择 {platform_label} 对应安装包
3. 按安装向导完成（Windows 注意勾选加入 PATH；macOS 按提示拖入应用程序）

## 安装验证

安装完成后，若该软件提供命令行入口，可在新终端验证；GUI 软件直接从开始菜单/启动台打开即可。

## 执行后建议

- 重启一次终端或注销重新登录，确保 PATH 生效
- 若打不开，检查是否装错架构（x64 / arm64）
"""

    key = name if name in TEMPLATES else display_name
    # Java display vs name
    if key not in TEMPLATES and "Java" in (name + display_name):
        key = "Java"

    script = ""
    lang = "powershell" if platform == "windows" else "bash"
    if key in TEMPLATES:
        if platform == "windows":
            script = TEMPLATES[key]["windows"](version)
        else:
            script = TEMPLATES[key]["unix"](version, platform_label)
    else:
        if platform == "windows":
            script = _ps_header(display_name, version) + f"""
# 通用尝试：winget 搜索安装
if (Get-Command winget -ErrorAction SilentlyContinue) {{
  winget search "{display_name}"
  winget install "{display_name}" --accept-package-agreements --accept-source-agreements
}} else {{
  Write-Host "请到官网搜索 {display_name} 安装包" -ForegroundColor Yellow
  exit 1
}}
Write-Host "==> 请手动验证 {display_name} 是否可用" -ForegroundColor Green
"""
        else:
            script = _bash_header(display_name, version, platform_label) + f"""
if command -v brew >/dev/null 2>&1; then
  brew search {name.lower().split()[0]}
  brew install {name.lower().split()[0]} || true
else
  echo "请到官网安装 {display_name}"
  exit 1
fi
echo "==> 请手动验证 {display_name}"
"""

    return f"""## 安装方案：{display_name} {version}（{platform_label}）

> 由「装了吗」模板引擎生成（AI 未配置或不可用时的可靠回退）。今天你装了吗？

## 运行说明

1. {"以 PowerShell 运行下方脚本（建议普通权限先试，失败再勾选管理员）" if platform == "windows" else "在终端执行下方 Bash 脚本"}
2. 保持网络畅通；包管理器首次使用可能较慢
3. 若提示权限不足，使用管理员/sudo 重试

## 一键安装脚本

```{lang}
{script.strip()}
```

## 安装验证

脚本末尾已包含验证命令。若命令未找到：关闭并重新打开终端后再试（PATH 未刷新是头号常见问题）。

## 执行后建议

- 新开一个终端窗口再验证命令
- 公司代理环境需配置包管理器代理
- 不要把学习教程和软件介绍混进安装步骤——装完就开干
"""
