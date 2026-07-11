param(
  [int]$EveryMinutes = 30,
  [string]$TaskName = "AutoKnowledgeBase-Ingest"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Runner = Join-Path $ScriptDir "run.ps1"

$Action = New-ScheduledTaskAction `
  -Execute "powershell.exe" `
  -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Runner`" ingest"

$Trigger = New-ScheduledTaskTrigger `
  -Once `
  -At (Get-Date).AddMinutes(1) `
  -RepetitionInterval (New-TimeSpan -Minutes $EveryMinutes) `
  -RepetitionDuration (New-TimeSpan -Days 3650)

Register-ScheduledTask `
  -TaskName $TaskName `
  -Action $Action `
  -Trigger $Trigger `
  -Description "Import files from the local knowledge-base inbox into the Obsidian vault." `
  -Force

Write-Host "Scheduled task installed: $TaskName"
Write-Host "Interval: every $EveryMinutes minutes"
