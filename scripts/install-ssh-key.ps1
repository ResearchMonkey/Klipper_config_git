# One-time: install your SSH public key on the Voron Pi (you will be prompted for the Pi password).
# After this, use: ssh voron
# Usage: .\scripts\install-ssh-key.ps1

$ErrorActionPreference = "Stop"
$pubKeyPath = Join-Path $env:USERPROFILE ".ssh\id_voron.pub"

if (-not (Test-Path $pubKeyPath)) {
    Write-Error "Missing $pubKeyPath. Generate it first (see README SSH section)."
    exit 1
}

Write-Host "Installing key on Voron@192.168.100.73 ..."
Write-Host "Enter your Pi password when prompted (last time for SSH)."
Write-Host ""

# Single-quoted remote command so PowerShell does not parse && or ~
ssh -o StrictHostKeyChecking=accept-new Voron@192.168.100.73 'mkdir -p .ssh && chmod 700 .ssh && touch .ssh/authorized_keys && chmod 600 .ssh/authorized_keys'

if ($LASTEXITCODE -ne 0) {
    Write-Error "ssh setup failed (wrong password or host unreachable)."
    exit 1
}

Get-Content $pubKeyPath | ssh Voron@192.168.100.73 'cat >> .ssh/authorized_keys'

if ($LASTEXITCODE -ne 0) {
    Write-Error "Failed to append public key."
    exit 1
}

Write-Host ""
Write-Host "Testing passwordless login via ssh voron ..."
ssh -o BatchMode=yes voron "echo SSH key login OK"

if ($LASTEXITCODE -eq 0) {
    Write-Host "Success. Use: ssh voron"
} else {
    Write-Host "Key was sent but passwordless login failed. Check .ssh/authorized_keys on the Pi."
    exit 1
}
