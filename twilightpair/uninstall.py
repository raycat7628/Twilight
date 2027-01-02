"""Removes what this app keeps on the PC. The system steps live in system.sh / reset.ps1."""
import os
import subprocess
import sys
from pathlib import Path

from . import app_updater, guests, i18n, keystore, system_check, trusted


def remove_data():
    """Saved session, API token and local files. Sunshine backups are kept on purpose."""
    store = keystore.abrir()
    if store:
        keystore.olvidar(store)
        if store.get_password(keystore.SERVICIO, "tailscale-api"):
            store.delete_password(keystore.SERVICIO, "tailscale-api")
    share = Path.home() / ".local" / "share"
    for path in (i18n.SETTINGS, guests.STATE, system_check.MARCA, trusted._BASE / "trusted.json",
                 share / "applications" / "twilightpair.desktop", (share / "icons" / "twilightpair").with_suffix(".png")):
        path.unlink(missing_ok=True)


def remove_program():
    """Deletes the executable. Source folders and packaged installs (/usr) are left alone."""
    program = sys.executable
    if not app_updater.empaquetada() or program.startswith("/usr/"):
        return False
    if os.name == "nt":
        # Windows cannot delete a running program: a hidden command does it a few seconds later.
        subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 6 >nul & del /f /q "{program}"',
                         creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        os.remove(program)
    return True
