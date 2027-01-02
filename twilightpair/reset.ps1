# Runs as administrator: reinstalls Sunshine from scratch or restores its configuration.
param([ValidateSet("reset", "restore", "uninstall-app", "uninstall-all")]$Action, [string]$Backup, [string]$Result, [string]$Language = "en")
$ErrorActionPreference = "Stop"
$config = "$env:ProgramFiles\Sunshine\config"
function T($en, $es) { if ($Language -eq "es") { $es } else { $en } }
function Winget($verb) {
    winget $verb -e --id LizardByte.Sunshine --source winget
    if ($LASTEXITCODE -ne 0) { throw "winget $verb failed" }
}
$code = 1
try {
    if ($Action -ne "uninstall-app") { Stop-Service SunshineService -ErrorAction SilentlyContinue }
    if ($Action -like "uninstall-*") {
        if ($Action -eq "uninstall-all" -and (Test-Path $config)) { Compress-Archive -Path "$config\*" -DestinationPath $Backup }
        foreach ($rule in "BeamQR", "Twilight", "TwilightPair") {
            Get-NetFirewallRule -DisplayName $rule -ErrorAction SilentlyContinue | Remove-NetFirewallRule
        }
        if ($Action -eq "uninstall-all") {
            Winget uninstall
            $ts = "$env:ProgramFiles\Tailscale\tailscale.exe"
            if (Test-Path $ts) {
                & $ts logout
                winget uninstall -e --id Tailscale.Tailscale --source winget
                if ($LASTEXITCODE -ne 0) { throw "winget uninstall Tailscale failed" }
            }
        }
    } elseif ($Action -eq "reset") {
        # Backup first: if it fails, nothing gets deleted.
        if (Test-Path $config) { Compress-Archive -Path "$config\*" -DestinationPath $Backup }
        foreach ($rule in "BeamQR", "Twilight", "TwilightPair") {
            Get-NetFirewallRule -DisplayName $rule -ErrorAction SilentlyContinue | Remove-NetFirewallRule
        }
        Winget uninstall
        if (Test-Path $config) { Remove-Item $config -Recurse -Force }
        Winget install
    } else {
        # Unpack aside first, so a broken zip does not destroy the current setup.
        $temp = Join-Path $env:TEMP ([guid]::NewGuid())
        Expand-Archive -Path $Backup -DestinationPath $temp
        if (Test-Path $config) { Remove-Item $config -Recurse -Force }
        Move-Item $temp $config
        Start-Service SunshineService
    }
    $code = 0
    Write-Host (T "Done." "Hecho.") -ForegroundColor Green
} catch {
    Write-Host "$(T 'Failed' 'Fallo'): $_" -ForegroundColor Red
}
Set-Content -Path $Result -Value $code
Read-Host (T "Press Enter to close" "Pulsa Intro para cerrar")
