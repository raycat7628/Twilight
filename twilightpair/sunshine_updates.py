"""Asks winget whether there is a newer Sunshine."""
import subprocess

from .installer import PAQUETES

ID = PAQUETES["sunshine"]
BASE = ["-e", "--id", ID, "--source", "winget"]


def hay_actualizacion(ejecutar=subprocess.run):
    """True or False; None if it could not be checked."""
    try:
        r = ejecutar(["winget", "list", *BASE, "--upgrade-available"],
                     capture_output=True, encoding="utf-8", errors="replace",
                     stdin=subprocess.DEVNULL, timeout=60,  # never sit waiting for an answer
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    # Look for the ID, not sentences: messages change with the Windows language.
    if ID in r.stdout:
        return True
    # 0x8A150014 is winget's code for "no such package found".
    return False if r.returncode & 0xFFFFFFFF in (0, 0x8A150014) else None


def actualizar(ejecutar=subprocess.run):
    return ejecutar(["winget", "upgrade", *BASE]).returncode == 0
