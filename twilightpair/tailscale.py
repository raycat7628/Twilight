"""Asks Tailscale this PC's name and IP."""
import json
import os
import shutil
import subprocess
from .i18n import tr


class ErrorTailscale(Exception):
    """Own error type, to show a clear message instead of a long traceback."""


def _buscar_ejecutable():
    # PATH does not always include Tailscale, so try the usual folder.
    ruta = shutil.which("tailscale")
    if ruta:
        return ruta
    # On Linux PATH is enough; this is the usual Windows folder.
    ruta = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                        "Tailscale", "tailscale.exe")
    if os.path.isfile(ruta):
        return ruta
    raise ErrorTailscale(tr('Tailscale not found. Is it installed?'))


def _estado():
    try:
        # Argument list (no shell): stops text from running as a command.
        salida = subprocess.run(
            [_buscar_ejecutable(), "status", "--json"],
            capture_output=True, encoding="utf-8", timeout=10, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        datos = json.loads(salida)
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        raise ErrorTailscale(f"{tr('Tailscale did not respond properly')}: {error}") from error

    return datos


def en_linea():
    """IPs of the machines in your network that Tailscale sees online."""
    pares = (_estado().get("Peer") or {}).values()
    return {ip for p in pares if p.get("Online") for ip in p.get("TailscaleIPs") or []}


def obtener_datos():
    """Returns (full_name, ip) of this PC inside Tailscale."""
    datos = _estado()
    if datos.get("BackendState") != "Running":
        raise ErrorTailscale(tr('Tailscale is not connected. Open it and sign in.'))

    yo = datos.get("Self") or {}
    ips = yo.get("TailscaleIPs") or []
    ip = next((i for i in ips if "." in i), None)  # IPv4: simpler for the MVP
    if not ip:
        raise ErrorTailscale(tr('Tailscale returned no IP address.'))
    # DNSName ends with a dot; strip it. Without a name the IP will do.
    nombre = (yo.get("DNSName") or "").rstrip(".") or ip
    return nombre, ip
