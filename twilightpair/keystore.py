"""Stores the Sunshine session ONLY in the system's encrypted store, never in a file."""
import json
import os

SERVICIO, CUENTA = "Twilight", "sunshine"


def abrir():
    """The system store, or None. Chosen by hand so it never falls back to plain text."""
    try:
        if os.name == "nt":
            from keyring.backends.Windows import WinVaultKeyring as Almacen
        else:  # GNOME Keyring or KWallet, through Secret Service
            from keyring.backends.SecretService import Keyring as Almacen
        Almacen.priority  # raises if unavailable
        return Almacen()
    except Exception:  # each system fails in its own way
        return None


def guardar(almacen, usuario, clave):
    almacen.set_password(SERVICIO, CUENTA, json.dumps([usuario, clave]))


def leer(almacen):
    """(user, password) or None."""
    texto = almacen.get_password(SERVICIO, CUENTA)
    return tuple(json.loads(texto)) if texto else None


def olvidar(almacen):
    if almacen.get_password(SERVICIO, CUENTA):
        almacen.delete_password(SERVICIO, CUENTA)
