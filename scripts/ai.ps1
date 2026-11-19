param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

$ErrorActionPreference = "Stop"
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $python) {
    Write-Error "未找到 Python 3.9+；请先安装 Python 或使用 uv。"
    exit 127
}

& $python.Source (Join-Path $PSScriptRoot "ai\cli.py") @CommandArgs
exit $LASTEXITCODE
