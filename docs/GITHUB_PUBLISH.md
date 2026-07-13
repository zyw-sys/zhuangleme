# 发布到 GitHub

本地已完成首次提交，敏感文件已排除（见下方清单）。

## 1. 在 GitHub 创建仓库

打开：https://github.com/new

- **Repository name**: `zhuangleme`
- **Visibility**: Public
- **不要**勾选 “Add a README”（本地已有）

## 2. 配置推送凭证（二选一）

### 方式 A：Windows 凭证管理器（已登录 GitHub 时推荐）

```powershell
cd d:\WorkSpace\Ai\zhuangleme
git -c credential.helper=manager -c credential.https://github.com.helper=manager push -u origin main
```

### 方式 B：Personal Access Token

1. GitHub → Settings → Developer settings → Personal access tokens
2. 创建 token，勾选 `repo` 权限
3. PowerShell 执行：

```powershell
$env:GITHUB_TOKEN = "ghp_你的token"
cd d:\WorkSpace\Ai\zhuangleme
git remote set-url origin "https://$env:GITHUB_TOKEN@github.com/zyw-sys/zhuangleme.git"
git push -u origin main
git remote set-url origin https://github.com/zyw-sys/zhuangleme.git
```

推送成功后建议撤销 token 或改用 SSH。

### 方式 B：安装 GitHub CLI

安装 [GitHub CLI](https://cli.github.com/) 后：

```powershell
gh auth login
cd d:\WorkSpace\Ai\zhuangleme
git push -u origin main
```

## 3. 一键脚本

```powershell
$env:GITHUB_TOKEN = "ghp_你的token"
.\scripts\publish-github.ps1
```

## 已忽略、不会提交的敏感文件

| 文件 | 说明 |
|------|------|
| `server/.env` | AI API Key、管理员密码 |
| `server/*.db` | 本地 SQLite 数据 |
| `node_modules/` | 依赖 |
| `dist/` | 构建产物 |

克隆后请复制 `server/.env.example` → `server/.env` 并填入自己的配置。
