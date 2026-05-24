# Pull live Klipper/Moonraker config from the printer via Moonraker HTTP API.
# Usage: .\scripts\sync-from-printer.ps1
#        .\scripts\sync-from-printer.ps1 -PrinterIp 192.168.100.73

param(
    [string]$PrinterIp = "192.168.100.73",
    [string]$OutDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
)

$BaseUrl = "http://${PrinterIp}/server/files/config"
$Files = @(
    "printer.cfg",
    "macros.cfg",
    "mainsail.cfg",
    "timelapse.cfg",
    "tacho_macros.cfg",
    "nitehawk-sb.cfg",
    "moonraker.conf",
    "crowsnest.conf",
    "sonar.conf"
)

Write-Host "Syncing config from $PrinterIp -> $OutDir"
$failed = @()

foreach ($name in $Files) {
    $dest = Join-Path $OutDir $name
    $code = curl.exe -s --connect-timeout 15 "$BaseUrl/$name" -o $dest -w "%{http_code}"
    if ($code -eq "200") {
        Write-Host "  OK  $name"
    } else {
        Write-Host "  FAIL $name (HTTP $code)"
        $failed += $name
    }
}

if ($failed.Count -gt 0) {
    Write-Error "Failed to download: $($failed -join ', ')"
    exit 1
}

Write-Host "Done. Review changes with: git diff"
