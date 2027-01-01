"""Asks for permission (UAC) ONLY for the repair script, because this app serves network connections."""
import ctypes
from pathlib import Path

from . import i18n

GUION = Path(__file__).with_name("repair.ps1")


def argumentos(puerto):
    # int() guarantees no text that could run slips in here.
    return f'-NoProfile -ExecutionPolicy Bypass -File "{GUION}" -Idioma {i18n.current} -Puerto {int(puerto)}'


def lanzar(puerto):
    """True if Windows opened the elevated window."""
    # "runas" is what shows the UAC window.
    resultado = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", "powershell.exe", argumentos(puerto), None, 1)
    return resultado > 32  # Windows convention: 32 or less is an error
