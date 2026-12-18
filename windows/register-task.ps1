# Register a task that starts tunnel.ps1 at logon. Run from an elevated PowerShell.
# Keep this file ASCII only.
param(
    [string]$ScriptPath = "$env:USERPROFILE\raspi-mcp-tunnel\tunnel.ps1",
    [string]$User = "$env:USERDOMAIN\$env:USERNAME",
    [string]$TaskName = 'raspi-mcp-tunnel'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $ScriptPath)) { throw "Not found: $ScriptPath" }

$action = New-ScheduledTaskAction `
    -Execute "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" `
    -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$ScriptPath`""
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $User
$principal = New-ScheduledTaskPrincipal -UserId $User -LogonType Interactive -RunLevel Limited
# ExecutionTimeLimit zero: the default would stop the task after 3 days.
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero)
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force
