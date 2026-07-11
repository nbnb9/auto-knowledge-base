param(
  [Parameter(Position = 0)]
  [ValidateSet("init", "ingest", "status", "reindex", "watch", "search", "ask", "add-url")]
  [string]$Command = "status",

  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$Rest
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ScriptDir

$env:PYTHONIOENCODING = "utf-8"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

python .\kb.py $Command @Rest
