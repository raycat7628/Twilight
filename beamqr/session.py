"""El "permiso temporal" que viaja dentro del QR."""
import hmac
import secrets
import threading
import time


class Sesion:
    def __init__(self, duracion, reloj=time.monotonic):
        # El reloj se puede sustituir en los tests para no esperar 5 minutos.
        # monotonic no salta si Windows cambia la hora.
        self.duracion = duracion
        self.reloj = reloj
        self._cerrojo = threading.Lock()  # el servidor atiende varias peticiones a la vez
        self._renovar()

    def _renovar(self):
        # secrets (y no random) genera valores imposibles de adivinar.
        self._token = secrets.token_urlsafe(16)
        self._fin = self.reloj() + self.duracion
        self._intentos = 0

    def gastar_intento(self, maximo=5):
        """Limita los envíos por QR, para que nadie bombardee a Sunshine."""
        with self._cerrojo:
            self._intentos += 1
            if self._intentos > maximo:
                self._renovar()
                return False
            return True

    def renovar(self):
        """Anula el QR actual: así cada QR sirve para un solo emparejamiento."""
        with self._cerrojo:
            self._renovar()

    def token_actual(self):
        """Devuelve (token, segundos_restantes), renovando si ha caducado."""
        with self._cerrojo:
            if self.reloj() >= self._fin:
                self._renovar()
            return self._token, int(self._fin - self.reloj())

    def es_valido(self, token):
        with self._cerrojo:
            # compare_digest tarda lo mismo acierte o no: no da pistas.
            iguales = hmac.compare_digest(token.encode(), self._token.encode())
            return iguales and self.reloj() < self._fin
