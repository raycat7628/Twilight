"""Trusted devices: they may switch on the QR and approve requests.

The PC stores only a hash of each key. The key works from one Tailscale IP, for 90 days without use."""
import hashlib, hmac, json, os, secrets, threading, time
from pathlib import Path

from . import config

DIAS = 90
_BASE = (Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "twilightpair" if config.LINUX
         else Path(os.environ.get("APPDATA") or Path.home()) / "TwilightPair")


def huella(clave):
    return hashlib.sha256(clave.encode()).hexdigest()


class Confianza:
    def __init__(self, archivo=_BASE / "trusted.json", reloj=time.time):
        self.archivo, self.reloj, self._cerrojo = Path(archivo), reloj, threading.RLock()
        try:
            datos = json.loads(self.archivo.read_text(encoding="utf-8"))
            self._lista = [d for d in datos if {"id", "nombre", "ip", "hash", "visto"} <= d.keys()]
        except (OSError, ValueError, TypeError, AttributeError):
            self._lista = []  # missing or damaged: nobody is trusted

    def _guardar(self, lista):
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.archivo.with_suffix(".new")
        temporal.write_text(json.dumps(lista), encoding="utf-8")
        os.chmod(temporal, 0o600)
        os.replace(temporal, self.archivo)
        self._lista = lista

    def lista(self):
        with self._cerrojo:
            return [dict(d) for d in self._lista if self.reloj() - d["visto"] < DIAS * 86400]

    def anadir(self, nombre, ip, hash_):
        with self._cerrojo:
            self._guardar([d for d in self.lista() if d["ip"] != ip] + [
                {"id": secrets.token_hex(8), "nombre": nombre, "ip": ip, "hash": hash_, "visto": self.reloj()}])

    def revocar(self, ident):
        with self._cerrojo:
            self._guardar([d for d in self._lista if d["id"] != ident])

    def reconocer(self, clave, ip):
        with self._cerrojo:
            for d in self.lista():
                if clave and d["ip"] == ip and hmac.compare_digest(d["hash"], huella(clave)):
                    if self.reloj() - d["visto"] > 3600:  # keep it alive while it is used
                        self._guardar([dict(x, visto=self.reloj()) if x["id"] == d["id"] else x
                                       for x in self._lista])
                    return d
        return None


class Alta:
    """One enrollment: single-use link, one applicant, a code to compare on both screens."""

    def __init__(self, reloj=time.monotonic):
        self.reloj, self.fin = reloj, reloj() + config.CADUCIDAD_SEGUNDOS
        self.token, self.datos, self.estado = secrets.token_urlsafe(16), None, "esperando"
        self._cerrojo = threading.Lock()

    def vigente(self):
        return self.reloj() < self.fin

    def pedir(self, nombre, ip):
        with self._cerrojo:
            if self.estado != "esperando" or not self.vigente():
                return None
            clave = secrets.token_urlsafe(32)  # useless until the PC confirms
            self.datos = {"nombre": nombre, "ip": ip, "hash": huella(clave),
                          "codigo": f"{secrets.randbelow(10**6):06d}"}
            self.estado = "pendiente"
            return clave

    def resolver(self, aceptar, confianza):
        with self._cerrojo:
            if self.estado != "pendiente" or not self.vigente():
                return
            if aceptar:
                confianza.anadir(self.datos["nombre"], self.datos["ip"], self.datos["hash"])
            self.estado = "ok" if aceptar else "rechazada"
