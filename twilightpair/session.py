"""The "temporary permission" carried inside the QR."""
import hmac
import secrets
import threading
import time


class Sesion:
    def __init__(self, duracion, reloj=time.monotonic):
        # Tests can replace the clock so they do not wait 5 minutes.
        # monotonic does not jump if Windows changes the time.
        self.duracion = duracion
        self.reloj = reloj
        self._cerrojo = threading.Lock()  # the server handles several requests at once
        self._renovar()

    def _renovar(self):
        # secrets (not random) produces values that cannot be guessed.
        self._token = secrets.token_urlsafe(16)
        self._fin = self.reloj() + self.duracion
        self._intentos = 0

    def gastar_intento(self, maximo=5):
        """Limits submissions per QR so nobody can flood Sunshine."""
        with self._cerrojo:
            self._intentos += 1
            if self._intentos > maximo:
                self._renovar()
                return False
            return True

    def renovar(self):
        """Voids the current QR, so each QR serves a single pairing."""
        with self._cerrojo:
            self._renovar()

    def token_actual(self):
        """Returns (token, seconds_left), renewing it if expired."""
        with self._cerrojo:
            if self.reloj() >= self._fin:
                self._renovar()
            return self._token, int(self._fin - self.reloj())

    def es_valido(self, token):
        with self._cerrojo:
            # compare_digest takes the same time right or wrong: it gives no clues.
            iguales = hmac.compare_digest(token.encode(), self._token.encode())
            return iguales and self.reloj() < self._fin
