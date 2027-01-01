# Se ejecuta como administrador. Hace solo lo que está escrito aquí.
param([int]$Puerto = 8765, [string]$Idioma = "en")
$ErrorActionPreference = "Stop"

function T($en, $es) { if ($Idioma -eq "es") { $es } else { $en } }

function Paso($titulo, $accion) {
    # Si un paso falla se avisa y se sigue con los demás.
    try { & $accion; Write-Host "[OK] $titulo" -ForegroundColor Green }
    catch { Write-Host "$(T '[FAILED]' '[FALLO]') $titulo : $_" -ForegroundColor Red }
}

Paso (T "Firewall rule for TwilightPair (Tailscale only)" "Cortafuegos para TwilightPair (solo desde Tailscale)") {
    # Borrar y crear evita reglas duplicadas al repetirlo.
    Get-NetFirewallRule -DisplayName "BeamQR" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Get-NetFirewallRule -DisplayName "Twilight" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Get-NetFirewallRule -DisplayName "TwilightPair" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    New-NetFirewallRule -DisplayName "TwilightPair" -Direction Inbound -Action Allow -Protocol TCP `
        -LocalPort $Puerto -RemoteAddress "100.64.0.0/10" | Out-Null
}

foreach ($nombre in "Tailscale", "SunshineService") {
    Paso (T "Service $nombre : automatic start and running" "Servicio $nombre : arranque automático y en marcha") {
        Set-Service -Name $nombre -StartupType Automatic
        Start-Service -Name $nombre
    }
}

if (Get-Service -Name "ViGEmBus" -ErrorAction SilentlyContinue) {
    Write-Host (T "[OK] ViGEmBus gamepad driver already installed" "[OK] Driver de mando ViGEmBus ya instalado") -ForegroundColor Green
} else {
    Write-Host (T "ViGEmBus not found (virtual Xbox 360 / DS4 gamepads). It is no longer maintained." "No encuentro ViGEmBus (mandos virtuales Xbox 360 / DS4). Ya no recibe mantenimiento.")
    if ((Read-Host (T "Install it? (y/N)" "¿Instalarlo? (s/N)")) -in "s", "y") {
        winget install -e --id ViGEm.ViGEmBus --source winget
        if ($LASTEXITCODE -eq 0) { Write-Host (T "Restart your PC." "Reinicia el PC.") } else { Write-Host (T "[FAILED] winget did not install it" "[FALLO] winget no lo instaló") }
    }
}
Read-Host (T "Done. Press Enter to close" "Terminado. Pulsa Intro para cerrar")
