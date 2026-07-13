param(
  [string]$Owner = "zyw-sys",
  [string]$Repo = "zhuangleme",
  [string]$Branch = "main"
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

Write-Host "==> 检查敏感文件是否被 git 跟踪..."
$tracked = git ls-files | Select-String -Pattern '\.env$|\.db$|node_modules|/dist/'
if ($tracked) {
  Write-Error "发现不应提交的文件: $tracked"
}

if (-not (Test-Path "server/.env.example")) {
  Write-Error "缺少 server/.env.example"
}

if (-not $env:GITHUB_TOKEN) {
  Write-Host "请先设置 GITHUB_TOKEN 环境变量（需 repo 权限）"
  Write-Host "示例: `$env:GITHUB_TOKEN = 'ghp_xxxx'"
  exit 1
}

$remote = "https://$($env:GITHUB_TOKEN)@github.com/$Owner/$Repo.git"
git remote remove origin 2>$null
git remote add origin $remote

Write-Host "==> 推送到 github.com/$Owner/$Repo ..."
git push -u origin $Branch

git remote set-url origin "https://github.com/$Owner/$Repo.git"
Write-Host "==> 完成: https://github.com/$Owner/$Repo"
