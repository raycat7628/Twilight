"""Estado detallado de cada programa y qué ofrecer en cada caso. Sin ventanas: se puede probar."""
import json
import ssl
import subprocess
import urllib.error
import urllib.request

from . import config, diagnostico, tailscale

# (programa, estado) -> (explicación, texto del botón)
PASOS = {
    ("tailscale", "falta"): ("No está instalado", "Instalar"),
    ("tailscale", "parado"): ("No está conectado", "Abrir Tailscale"),
    ("tailscale", "sin_sesion"): ("Falta iniciar sesión o crear cuenta", "Iniciar sesión"),
    ("sunshine", "falta"): ("No está instalado", "Instalar"),
    ("sunshine", "parado"): ("No está en marcha", f"Configurar {config.SISTEMA}"),
    ("sunshine", "sin_usuario"): ("Falta crear tu usuario", "Crear usuario"),
}


def estado_tailscale(datos):
    backend = datos.get("BackendState")
    return {"Running": "listo", "NeedsLogin": "sin_sesion"}.get(backend, "parado")


def _tailscale():
    try:
        salida = subprocess.run(
            [tailscale._buscar_ejecutable(), "status", "--json"],
            capture_output=True, encoding="utf-8", timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return estado_tailscale(json.loads(salida))
    except tailscale.ErrorTailscale:
        return "falta"
    except (subprocess.SubprocessError, OSError, ValueError):
        return "parado"


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None  # queremos VER la redirección, no seguirla


def _sin_usuario():
    """Un Sunshine sin usuario redirige a su página de bienvenida."""
    abridor = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _SinRedireccion,
        urllib.request.HTTPSHandler(context=ssl._create_unverified_context()))
    try:
        abridor.open("https://127.0.0.1:47990/api/pin", timeout=3).close()
    except urllib.error.HTTPError as error:
        return "welcome" in error.headers.get("Location", "")
    except OSError:
        pass
    return False


def revisar():
    sunshine = diagnostico._sunshine()
    if sunshine == "listo" and _sin_usuario():
        sunshine = "sin_usuario"
    return {"tailscale": _tailscale(), "sunshine": sunshine}
