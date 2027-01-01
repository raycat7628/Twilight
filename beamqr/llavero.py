"""Guarda la sesión de Sunshine SOLO en el almacén cifrado del sistema, nunca en un archivo."""
import json
import os

SERVICIO, CUENTA = "Twilight", "sunshine"


def abrir():
    """El almacén del sistema, o None. Elegido a mano para no caer nunca en uno de texto plano."""
    try:
        if os.name == "nt":
            from keyring.backends.Windows import WinVaultKeyring as Almacen
        else:  # GNOME Keyring o KWallet, a través de Secret Service
            from keyring.backends.SecretService import Keyring as Almacen
        Almacen.priority  # lanza un error si no está disponible
        return Almacen()
    except Exception:  # cada sistema falla de una forma distinta
        return None


def guardar(almacen, usuario, clave):
    almacen.set_password(SERVICIO, CUENTA, json.dumps([usuario, clave]))


def leer(almacen):
    """(usuario, clave) o None."""
    texto = almacen.get_password(SERVICIO, CUENTA)
    return tuple(json.loads(texto)) if texto else None


def olvidar(almacen):
    if almacen.get_password(SERVICIO, CUENTA):
        almacen.delete_password(SERVICIO, CUENTA)
