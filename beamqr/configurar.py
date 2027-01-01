"""Pide permiso (UAC) SOLO para el guion de reparación.

Twilight atiende conexiones de red, así que no debe ejecutarse entero como administrador.
"""
import ctypes
from pathlib import Path

from . import idiomas

GUION = Path(__file__).with_name("reparar.ps1")


def argumentos(puerto):
    # int() garantiza que aquí no se cuele texto que acabe ejecutándose.
    return f'-NoProfile -ExecutionPolicy Bypass -File "{GUION}" -Idioma {idiomas.actual} -Puerto {int(puerto)}'


def lanzar(puerto):
    """True si Windows abrió la ventana con permisos."""
    # "runas" es lo que hace aparecer la ventana de UAC.
    resultado = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", "powershell.exe", argumentos(puerto), None, 1)
    return resultado > 32  # convención de Windows: 32 o menos es error
