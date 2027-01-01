"""Instala con winget, y solo lo que la lista de abajo permite."""
import subprocess
from .idiomas import tr


PAQUETES = {"tailscale": "Tailscale.Tailscale", "sunshine": "LizardByte.Sunshine"}


def orden(programa):
    # -e y --source winget: ese paquete exacto, no uno de nombre parecido.
    # No aceptamos licencias en tu nombre: winget te las preguntará en la consola.
    return ["winget", "install", "-e", "--id", PAQUETES[programa], "--source", "winget"]


def instalar(programa, ejecutar=subprocess.run):
    """Devuelve True si winget terminó bien. La salida se ve en la consola."""
    try:
        return ejecutar(orden(programa)).returncode == 0
    except OSError:
        print(tr("No encuentro winget. Actualiza 'Instalador de aplicación' en Microsoft Store."))
        return False
