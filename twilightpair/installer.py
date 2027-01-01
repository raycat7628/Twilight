"""Installs with winget, and only what the list below allows."""
import subprocess
from .i18n import tr


PAQUETES = {"tailscale": "Tailscale.Tailscale", "sunshine": "LizardByte.Sunshine"}


def orden(programa):
    # -e and --source winget: that exact package, not one with a similar name.
    # We accept no licenses for you: winget asks in the console.
    return ["winget", "install", "-e", "--id", PAQUETES[programa], "--source", "winget"]


def instalar(programa, ejecutar=subprocess.run):
    """Returns True if winget finished well. Output is shown in the console."""
    try:
        return ejecutar(orden(programa)).returncode == 0
    except OSError:
        print(tr("winget not found. Update 'App Installer' from Microsoft Store."))
        return False
