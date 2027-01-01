"""Actualiza Twilight desde GitHub Releases. No necesita claves: el repositorio es público."""
import hashlib
import json
import os
import ssl
import subprocess
import sys
import urllib.request

from . import config
from .idiomas import tr


PAGINA = f"https://github.com/{config.REPO}/releases/latest"
API = f"https://api.github.com/repos/{config.REPO}/releases/latest"
ARCHIVO = "TwilightPair.exe" if os.name == "nt" else "TwilightPair-linux-x86_64"


def version(texto):
    """"v3.10" -> (3, 10). Por partes, porque 3.10 es más nueva que 3.9."""
    return tuple(int(n) for n in texto.lstrip("v").split("."))


def empaquetada():
    return getattr(sys, "frozen", False)  # lo marca PyInstaller


def _abrir(url):
    if not url.startswith("https://"):
        raise ValueError(tr("solo se descarga por https"))
    contexto = ssl.create_default_context()
    # El binario creado en Ubuntu no siempre encuentra los certificados de otra distribución.
    for ruta in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"):
        if os.path.isfile(ruta):
            contexto.load_verify_locations(ruta)
    peticion = urllib.request.Request(url, headers={"User-Agent": "Twilight"})
    return urllib.request.urlopen(peticion, timeout=30, context=contexto)


def elegir(datos, actual=config.VERSION, archivo=ARCHIVO):
    """Devuelve la versión nueva, o None si no hay nada que instalar."""
    nueva = datos.get("tag_name", "").lstrip("v")
    if not nueva or version(nueva) <= version(actual):
        return None
    for a in datos.get("assets", []):
        huella = a.get("digest") or ""
        # Sin huella no podemos comprobar la descarga, así que no se ofrece.
        if a.get("name") == archivo and huella.startswith("sha256:"):
            return {"version": nueva, "url": a["browser_download_url"], "sha256": huella[7:]}
    return None


def buscar():
    with _abrir(API) as respuesta:
        return elegir(json.load(respuesta))


def sustituir(nuevo, destino):
    # Windows no deja sobrescribir un programa abierto, pero sí cambiarle el nombre.
    if os.name == "nt":
        os.replace(destino, destino + ".old")
    try:
        os.replace(nuevo, destino)
    except OSError:
        if os.name == "nt":
            os.replace(destino + ".old", destino)  # dejamos todo como estaba
        raise


def instalar(nueva, destino=None, abrir=_abrir, reiniciar=True):
    destino = destino or sys.executable
    temporal = destino + ".new"
    try:
        huella = hashlib.sha256()
        with abrir(nueva["url"]) as origen, open(temporal, "wb") as salida:
            while trozo := origen.read(1 << 20):
                huella.update(trozo)
                salida.write(trozo)
        if huella.hexdigest() != nueva["sha256"]:
            raise ValueError(tr("la descarga está incompleta o alterada"))
        os.chmod(temporal, 0o755)
        sustituir(temporal, destino)
    finally:
        if os.path.exists(temporal):
            os.remove(temporal)
    if reiniciar:
        # La copia nueva no debe heredar las carpetas temporales de la vieja.
        entorno = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
        if os.name != "nt":
            entorno.pop("LD_LIBRARY_PATH", None)
            if "LD_LIBRARY_PATH_ORIG" in entorno:
                entorno["LD_LIBRARY_PATH"] = entorno["LD_LIBRARY_PATH_ORIG"]
        subprocess.Popen([destino], env=entorno)


def limpiar():
    """Borra la versión anterior que quedó en Windows."""
    if empaquetada():
        try:
            os.remove(sys.executable + ".old")
        except OSError:
            pass  # no existe o aún está cerrándose: se borrará otro día
