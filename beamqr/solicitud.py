"""La petición de un móvil mientras espera que la apruebes en el PC."""
import threading
import time
from dataclasses import dataclass

VIDA_SOLICITUD = 120  # segundos; pasado esto, el PIN ya no es de fiar


@dataclass
class Solicitud:
    token: str      # permite al móvil consultar SU resultado
    id: str         # identificador que dio Sunshine
    nombre: str
    ip: str
    pin: str
    creada: float
    estado: str = "pendiente"  # pendiente, enviando, ok, fallo, rechazada, caducada
    tipo: str = ""  # movil, laptop o pc


def elegir_pendiente(pendientes, ip):
    """Solo vale la solicitud de Moonlight hecha desde el mismo móvil que envía el PIN."""
    propias = [p for p in pendientes
               if p.get("id") and p.get("address", "").removeprefix("::ffff:") == ip]
    return propias[-1] if propias else None


class Buzon:
    """Guarda una sola solicitud: es más fácil saber qué estás aprobando."""

    def __init__(self, reloj=time.monotonic):
        self.reloj = reloj
        self._actual = None
        self._cerrojo = threading.Lock()

    def _revisar(self):
        # Se comprueba al consultar: así no hace falta un temporizador aparte.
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
        """Libera el hueco aunque la solicitud siga pendiente o enviándose."""
        with self._cerrojo:
            a = self._actual
            if a and a.estado in ("pendiente", "enviando"):
                a.estado, a.pin = "rechazada", ""

    def tomar(self, id_solicitud):
        """Pasa de pendiente a enviando UNA sola vez (un doble clic no repite)."""
        with self._cerrojo:
            a = self._revisar()
            if not a or a.id != id_solicitud or a.estado != "pendiente":
                return None
            a.estado = "enviando"
            return a
