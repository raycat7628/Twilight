"""A device's request while it waits for you to approve it on the PC."""
import threading
import time
from dataclasses import dataclass

VIDA_SOLICITUD = 120  # seconds; after this the PIN can no longer be trusted


@dataclass
class Solicitud:
    token: str      # lets the device check ITS result
    id: str         # identifier given by Sunshine
    nombre: str
    ip: str
    pin: str
    creada: float
    estado: str = "pendiente"  # internal states: pendiente, enviando, ok, fallo, rechazada, caducada
    tipo: str = ""  # movil, laptop or pc


def elegir_pendiente(pendientes, ip):
    """Only the Moonlight request made from the same device that sends the PIN counts."""
    propias = [p for p in pendientes
               if p.get("id") and p.get("address", "").removeprefix("::ffff:") == ip]
    return propias[-1] if propias else None


class Buzon:
    """Holds a single request: it is easier to know what you are approving."""

    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self._actual = None
        self._cerrojo = threading.Lock()

    def _revisar(self):
        # Checked on read, so no separate timer is needed.
        a = self._actual
        if a and a.estado == "pendiente" and self.reloj() - a.creada >= VIDA_SOLICITUD:
            a.estado, a.pin = "caducada", ""
        return a

    def ver(self):
        with self._cerrojo:
            return self._revisar()

    def dejar(self, solicitud):
        with self._cerrojo:
            a = self._revisar()
            if a and a.estado in ("pendiente", "enviando"):
                return False
            self._actual = solicitud
            return True

    def cancelar(self):
        """Frees the slot even if the request is still pending or being sent."""
        with self._cerrojo:
            a = self._actual
            if a and a.estado in ("pendiente", "enviando"):
                a.estado, a.pin = "rechazada", ""

    def tomar(self, id_solicitud):
        """Moves from pending to sending only ONCE (a double click does not repeat)."""
        with self._cerrojo:
            a = self._revisar()
            if not a or a.id != id_solicitud or a.estado != "pendiente":
                return None
            a.estado = "enviando"
            return a
