"""Detailed state of each program and what to offer in each case. No windows, so it can be tested."""
import json
import ssl
import subprocess
import urllib.error
import urllib.request

from . import config, diagnostics, tailscale

# (program, state) -> (explanation, button text)
PASOS = {
    ("tailscale", "falta"): ('Not installed', 'Install'),
    ("tailscale", "parado"): ('Not connected', 'Open Tailscale'),
    ("tailscale", "sin_sesion"): ('Sign in or create an account', 'Sign in'),
    ("sunshine", "falta"): ('Not installed', 'Install'),
    ("sunshine", "parado"): ('Not running', f"Configurar {config.SISTEMA}"),
    ("sunshine", "sin_usuario"): ('Create your user', 'Create user'),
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
        return None  # we want to SEE the redirect, not follow it


def _sin_usuario():
    """A Sunshine without a user redirects to its welcome page."""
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
    sunshine = diagnostics._sunshine()
    if sunshine == "listo" and _sin_usuario():
        sunshine = "sin_usuario"
    return {"tailscale": _tailscale(), "sunshine": sunshine}
