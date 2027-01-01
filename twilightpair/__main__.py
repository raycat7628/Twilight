"""Entry point: wires the blocks together. Run with python -m twilightpair"""
import getpass
import sys
import threading
import webbrowser

from . import wizard, config, tailscale
from .server import crear_servidores
from .session import Sesion
from .sunshine import ErrorSunshine, Sunshine


def main():
    try:
        wizard.preparar(forzar="--asistente" in sys.argv)
        nombre, ip = tailscale.obtener_datos()
        # Asked every time and kept only in memory: no passwords in files.
        usuario = input("Sunshine username: ")
        sunshine = Sunshine(config.SUNSHINE_URL, usuario, getpass.getpass("Password: "))
        sunshine.pendientes()  # check right away that the credentials work
        sesion = Sesion(config.CADUCIDAD_SEGUNDOS)
        panel, movil = crear_servidores(sesion, sunshine, nombre, ip, config.PUERTO)
    except tailscale.ErrorTailscale as error:
        sys.exit(f"Error: {error}")
    except ErrorSunshine as error:
        sys.exit(f"Error: {error}")
    except KeyboardInterrupt:
        sys.exit("\nBye.")
    except OSError as error:
        sys.exit(f"Cannot open port {config.PUERTO} (is the app already open?): {error}")

    # Each server waits forever, so one of them runs in another thread.
    threading.Thread(target=movil.serve_forever, daemon=True).start()
    direccion = f"http://127.0.0.1:{config.PUERTO}/"
    print(f"Panel: {direccion}\nPC on Tailscale: {nombre}\nCtrl+C to quit.")
    webbrowser.open(direccion)
    try:
        panel.serve_forever()
    except KeyboardInterrupt:
        print("\nBye.")


if __name__ == "__main__":
    main()
