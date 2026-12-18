# Keep the SSH tunnel to the Raspberry Pi open. Reconnects 10 seconds after a disconnect.
# Keep this file ASCII only (Windows PowerShell 5.1 misreads UTF-8 without BOM).
param([string]$HostAlias = 'raspi-mcp-tunnel')

$ssh = "$env:SystemRoot\System32\OpenSSH\ssh.exe"
$log = Join-Path $PSScriptRoot 'tunnel.log'
# ssh keeps its log file locked while connected, so it gets a separate file.
$sshLog = Join-Path $PSScriptRoot 'ssh.log'

while ($true) {
    if ((Test-Path $log) -and ((Get-Item $log).Length -gt 1MB)) {
        Move-Item $log "$log.old" -Force
    }
    Add-Content $log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') start"
    & $ssh -N -E $sshLog -o ConnectTimeout=10 $HostAlias
    $code = $LASTEXITCODE
    if (Test-Path $sshLog) {
        Get-Content $sshLog | Add-Content $log
        Remove-Item $sshLog
    }
    Add-Content $log "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') exit code $code, retry in 10s"
    Start-Sleep -Seconds 10
}
