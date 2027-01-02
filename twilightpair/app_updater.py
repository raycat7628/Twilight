"""Updates the app from GitHub Releases. No keys needed: the repository is public."""
import hashlib
import json
import os
import ssl
import subprocess
import sys
import urllib.request

from . import config
from .i18n import tr


PAGINA = f"https://github.com/{config.REPO}/releases/latest"
API = f"https://api.github.com/repos/{config.REPO}/releases/latest"
ARCHIVO = "TwilightPair.exe" if os.name == "nt" else "TwilightPair-linux-x86_64"


def version(texto):
    """"v3.10" -> (3, 10). By parts, because 3.10 is newer than 3.9."""
    return tuple(int(n) for n in texto.lstrip("v").split("."))


def empaquetada():
    return getattr(sys, "frozen", False)  # set by PyInstaller


def gestionada(ruta=None):
    """True if a package manager installed this copy: then pacman or apt update it."""
    if not config.LINUX:
        return False
    ruta = os.path.realpath(ruta or (sys.executable if empaquetada() else __file__))
    return ruta.startswith(("/usr/", "/opt/")) and not ruta.startswith("/usr/local/")


def _abrir(url):
    if not url.startswith("https://"):
        raise ValueError(tr('only https downloads are allowed'))
    contexto = ssl.create_default_context()
    # A binary built on Ubuntu does not always find another distribution's certificates.
    for ruta in ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt"):
        if os.path.isfile(ruta):
            contexto.load_verify_locations(ruta)
    peticion = urllib.request.Request(url, headers={"User-Agent": "Twilight"})
    return urllib.request.urlopen(peticion, timeout=30, context=contexto)


def elegir(datos, actual=config.VERSION, archivo=ARCHIVO):
    """Returns the new version, or None if there is nothing to install."""
    nueva = datos.get("tag_name", "").lstrip("v")
    if not nueva or version(nueva) <= version(actual):
        return None
    for a in datos.get("assets", []):
        huella = a.get("digest") or ""
        # Without a hash the download cannot be checked, so it is not offered.
        if a.get("name") == archivo and huella.startswith("sha256:"):
            return {"version": nueva, "url": a["browser_download_url"], "sha256": huella[7:]}
    return None


def buscar():
    with _abrir(API) as respuesta:
        return elegir(json.load(respuesta))


def sustituir(nuevo, destino):
    # Windows cannot overwrite a running program, but it can rename it.
    if os.name == "nt":
        os.replace(destino, destino + ".old")
    try:
        os.replace(nuevo, destino)
    except OSError:
        if os.name == "nt":
            os.replace(destino + ".old", destino)  # leave everything as it was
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
            raise ValueError(tr('the download is incomplete or altered'))
        os.chmod(temporal, 0o755)
        sustituir(temporal, destino)
    finally:
        if os.path.exists(temporal):
            os.remove(temporal)
    if reiniciar:
        # The new copy must not inherit the old one's temporary folders.
        entorno = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1", TWILIGHTPAIR_RESTARTED="1")
        if os.name != "nt":
            entorno.pop("LD_LIBRARY_PATH", None)
            if "LD_LIBRARY_PATH_ORIG" in entorno:
                entorno["LD_LIBRARY_PATH"] = entorno["LD_LIBRARY_PATH_ORIG"]
        subprocess.Popen([destino], env=entorno)


def limpiar():
    """Removes the previous version left behind on Windows."""
    if empaquetada():
        try:
            os.remove(sys.executable + ".old")
        except OSError:
            pass  # missing or still closing: it will be removed another day
