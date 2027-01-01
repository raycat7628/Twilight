"""Has "Set up" already been run? Only looks; changes nothing and needs no admin."""
import os
import subprocess
from pathlib import Path

from . import config

# system.sh creates this file only if all its steps succeed.
MARCA = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "twilightpair" / "configured"

# On Windows the real state is checked: the firewall rule and both services.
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
