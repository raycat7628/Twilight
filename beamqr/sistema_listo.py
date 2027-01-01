"""¿Ya se ejecutó «Configurar»? Solo mira; no cambia nada ni pide administrador."""
import os
import subprocess
from pathlib import Path

from . import config

# sistema.sh crea este archivo solo si todos sus pasos salen bien.
MARCA = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "twilightpair" / "configured"

# En Windows se comprueba la realidad: la regla del cortafuegos y los dos servicios.
CONSULTA = ("$r = Get-NetFirewallRule -DisplayName 'TwilightPair' -ErrorAction SilentlyContinue; "
            "$s = @(Get-Service Tailscale, SunshineService -ErrorAction SilentlyContinue | "
            "Where-Object { $_.Status -eq 'Running' -and $_.StartType -eq 'Automatic' }); "
            "if ($r -and $s.Count -eq 2) { exit 0 } else { exit 1 }")


def configurado():
    if config.LINUX:
        return MARCA.is_file()
    return subprocess.run(["powershell", "-NoProfile", "-Command", CONSULTA], capture_output=True,
                          timeout=30, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
                          ).returncode == 0
