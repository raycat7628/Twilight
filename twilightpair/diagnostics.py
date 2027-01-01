"""Looks at what this PC has. Only observes: never installs or changes anything."""
import os
import shutil
import socket

from . import config, tailscale

NOMBRES = {"tailscale": "Tailscale", "sunshine": "Sunshine"}


def clasificar(instalado, respondiendo):
    """Three possible states, like a small truth table."""
    if respondiendo:
        return "listo"
    return "parado" if instalado else "falta"


def _tailscale():
    try:
        tailscale.obtener_datos()
        return "listo"
    except tailscale.ErrorTailscale:
        try:
            tailscale._buscar_ejecutable()
            return "parado"
        except tailscale.ErrorTailscale:
            return "falta"


def _sunshine():
    exe = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                       "Sunshine", "sunshine.exe")
    try:
        # If its local web accepts connections, it is running.
        with socket.create_connection(("127.0.0.1", 47990), timeout=1):
            abierto = True
    except OSError:
        abierto = False
    instalado = shutil.which("sunshine") if config.LINUX else os.path.isfile(exe)
    return clasificar(bool(instalado), abierto)


def revisar():
    return {"tailscale": _tailscale(), "sunshine": _sunshine()}
