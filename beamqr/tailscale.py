"""Pregunta a Tailscale cómo se llama este PC y qué IP tiene."""
import json
import os
import shutil
import subprocess
from .idiomas import tr


class ErrorTailscale(Exception):
    """Error propio para mostrar un mensaje claro en vez de una traza larga."""


def _buscar_ejecutable():
    # El PATH no siempre incluye Tailscale, así que probamos la carpeta habitual.
    ruta = shutil.which("tailscale")
    if ruta:
        return ruta
    # En Linux basta con el PATH; esto es la carpeta habitual de Windows.
    ruta = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"),
                        "Tailscale", "tailscale.exe")
    if os.path.isfile(ruta):
        return ruta
    raise ErrorTailscale(tr("No encuentro Tailscale. ¿Está instalado?"))


def _estado():
    try:
        # Lista de argumentos (sin shell): evita que un texto se ejecute como comando.
        salida = subprocess.run(
            [_buscar_ejecutable(), "status", "--json"],
            capture_output=True, encoding="utf-8", timeout=10, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        datos = json.loads(salida)
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        raise ErrorTailscale(f"{tr('Tailscale no respondió bien')}: {error}") from error

    return datos


def en_linea():
    """IPs de los equipos de tu red que Tailscale ve conectados."""
    pares = (_estado().get("Peer") or {}).values()
    return {ip for p in pares if p.get("Online") for ip in p.get("TailscaleIPs") or []}


def obtener_datos():
    """Devuelve (nombre_completo, ip) de este PC dentro de Tailscale."""
    datos = _estado()
    if datos.get("BackendState") != "Running":
        raise ErrorTailscale(tr("Tailscale no está conectado. Ábrelo e inicia sesión."))

    yo = datos.get("Self") or {}
    ips = yo.get("TailscaleIPs") or []
    ip = next((i for i in ips if "." in i), None)  # IPv4: más simple para el MVP
    if not ip:
        raise ErrorTailscale(tr("Tailscale no me ha dado ninguna IP."))
    # DNSName termina en punto; lo quitamos. Si no hay nombre, sirve la IP.
    nombre = (yo.get("DNSName") or "").rstrip(".") or ip
    return nombre, ip
