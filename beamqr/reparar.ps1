# Se ejecuta como administrador. Hace solo lo que está escrito aquí.
param([int]$Puerto = 8765)
$ErrorActionPreference = "Stop"

function Paso($titulo, $accion) {
    # Si un paso falla se avisa y se sigue con los demás.
    try { & $accion; Write-Host "[OK] $titulo" -ForegroundColor Green }
    catch { Write-Host "[FALLO] $titulo : $_" -ForegroundColor Red }
}

Paso "Cortafuegos para Twilight (solo desde Tailscale)" {
    # Borrar y crear evita reglas duplicadas al repetirlo.
    Get-NetFirewallRule -DisplayName "BeamQR" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    Get-NetFirewallRule -DisplayName "Twilight" -ErrorAction SilentlyContinue | Remove-NetFirewallRule
    New-NetFirewallRule -DisplayName "Twilight" -Direction Inbound -Action Allow -Protocol TCP `
        -LocalPort $Puerto -RemoteAddress "100.64.0.0/10" | Out-Null
}

foreach ($nombre in "Tailscale", "SunshineService") {
    Paso "Servicio $nombre : arranque automático y en marcha" {
        Set-Service -Name $nombre -StartupType Automatic
        Start-Service -Name $nombre
    }
}

if (Get-Service -Name "ViGEmBus" -ErrorAction SilentlyContinue) {
    Write-Host "[OK] Driver de mando ViGEmBus ya instalado" -ForegroundColor Green
} else {
    Write-Host "No encuentro ViGEmBus (mandos virtuales Xbox 360 / DS4). Ya no recibe mantenimiento."
    if ((Read-Host "¿Instalarlo? (s/N)") -eq "s") {
        winget install -e --id ViGEm.ViGEmBus --source winget
        if ($LASTEXITCODE -eq 0) { Write-Host "Reinicia el PC." } else { Write-Host "[FALLO] winget no lo instaló" }
    }
}
Read-Host "Terminado. Pulsa Intro para cerrar"
