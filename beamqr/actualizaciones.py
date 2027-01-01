"""Pregunta a winget si hay un Sunshine más nuevo."""
import subprocess

from .instalador import PAQUETES

ID = PAQUETES["sunshine"]
BASE = ["-e", "--id", ID, "--source", "winget"]


def hay_actualizacion(ejecutar=subprocess.run):
    """True o False; None si no se pudo comprobar."""
    try:
        r = ejecutar(["winget", "list", *BASE, "--upgrade-available"],
                     capture_output=True, encoding="utf-8", errors="replace",
                     stdin=subprocess.DEVNULL, timeout=60,  # nunca quedarse esperando una respuesta
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    # Buscamos el ID, no frases: los mensajes cambian con el idioma de Windows.
    if ID in r.stdout:
        return True
    # 0x8A150014 es el código de winget para "no encontré ningún paquete así".
    return False if r.returncode & 0xFFFFFFFF in (0, 0x8A150014) else None


def actualizar(ejecutar=subprocess.run):
    return ejecutar(["winget", "upgrade", *BASE]).returncode == 0
