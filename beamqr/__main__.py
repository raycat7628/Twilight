"""Punto de arranque: conecta los bloques. Se ejecuta con  py -m beamqr"""
import getpass
import sys
import threading
import webbrowser

from . import asistente, config, tailscale
from .server import crear_servidores
from .session import Sesion
from .sunshine import ErrorSunshine, Sunshine


def main():
    try:
        asistente.preparar(forzar="--asistente" in sys.argv)
        nombre, ip = tailscale.obtener_datos()
        # Se piden cada vez y solo viven en memoria: nada de contraseñas en archivos.
        usuario = input("Usuario de Sunshine: ")
        sunshine = Sunshine(config.SUNSHINE_URL, usuario, getpass.getpass("Contraseña: "))
        sunshine.pendientes()  # comprueba ya que las credenciales valen
        sesion = Sesion(config.CADUCIDAD_SEGUNDOS)
        panel, movil = crear_servidores(sesion, sunshine, nombre, ip, config.PUERTO)
    except tailscale.ErrorTailscale as error:
        sys.exit(f"Error: {error}")
    except ErrorSunshine as error:
        sys.exit(f"Error: {error}")
    except KeyboardInterrupt:
        sys.exit("\nAdiós.")
    except OSError as error:
        sys.exit(f"No puedo abrir el puerto {config.PUERTO} (¿Twilight ya abierto?): {error}")

    # Cada servidor se queda esperando para siempre; por eso uno va en otro hilo.
    threading.Thread(target=movil.serve_forever, daemon=True).start()
    direccion = f"http://127.0.0.1:{config.PUERTO}/"
    print(f"Panel: {direccion}\nPC en Tailscale: {nombre}\nCtrl+C para salir.")
    webbrowser.open(direccion)
    try:
        panel.serve_forever()
    except KeyboardInterrupt:
        print("\nAdiós.")


if __name__ == "__main__":
    main()
