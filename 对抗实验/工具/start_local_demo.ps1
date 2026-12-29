param(
    [string]$EnvironmentPath = '',
    [string]$RuntimeName = 'itime-review-20261216'
)
$ErrorActionPreference = 'Stop'
$workspace = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$repo = Join-Path $workspace '.tmp/itime-opponent'
if (-not $EnvironmentPath) { $EnvironmentPath = Join-Path $workspace '.tmp/opponent-py312' }
$python = Join-Path $EnvironmentPath 'python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw '缺少独立 Python 3.12 环境，请先按实验报告安装。' }
if ($RuntimeName -notmatch '^[a-zA-Z0-9-]+$') { throw 'RuntimeName 只允许字母、数字和连字符' }
$env:MODEL_MODE = 'fixture'
$env:APP_DATA_DIR = Join-Path $repo ('.runtime/' + $RuntimeName)
$env:PYTHONUTF8 = '1'
if (-not (Test-Path -LiteralPath (Join-Path $env:APP_DATA_DIR 'app.sqlite3'))) {
    throw '实验数据库尚未初始化，请先运行 run_local_review.py prepare。'
}
Push-Location $repo
try {
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8766
    if ($LASTEXITCODE -ne 0) { throw ('服务退出码：' + $LASTEXITCODE) }
} finally {
    Pop-Location
}
