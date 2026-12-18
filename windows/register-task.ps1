# Register a task that starts tunnel.ps1 at logon. Run from an elevated PowerShell.
# Keep this file ASCII only.
param(
    [string]$ScriptPath = "$env:USERPROFILE\raspi-mcp-tunnel\tunnel.ps1",
    [string]$User = "$env:USERDOMAIN\$env:USERNAME",
    [string]$TaskName = 'raspi-mcp-tunnel'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $ScriptPath)) { throw "Not found: $ScriptPath" }

# conhost --headless: with Windows Terminal as the default terminal, -WindowStyle Hidden leaves a window open.
$action = New-ScheduledTaskAction `
    -Execute "$env:SystemRoot\System32\conhost.exe" `
    -Argument "--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $User
$principal = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive -RunLevel Limited
# ExecutionTimeLimit zero: the default would stop the task after 3 days.
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force
