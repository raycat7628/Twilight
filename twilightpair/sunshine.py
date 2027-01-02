"""Talks to the API of the Sunshine on this same PC."""
import base64
import http.client
import json
import ssl
import urllib.error
import urllib.request

from .i18n import tr


class ErrorSunshine(Exception):
    def __init__(self, mensaje, codigo=None):
        super().__init__(mensaje)
        self.codigo = codigo  # HTTP status code, if there was one


class Sunshine:
    def __init__(self, url, usuario, clave):
        self.url = url
        credencial = base64.b64encode(f"{usuario}:{clave}".encode()).decode()
        self.cabeceras = {"Authorization": f"Basic {credencial}",
                          "Content-Type": "application/json"}
        # Sunshine uses its own certificate. We skip verification only because
        # config.py points to 127.0.0.1; with another machine this would be unsafe.
        contexto = ssl._create_unverified_context()
        # ProxyHandler({}): the password must never go through a proxy.
        self.abridor = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=contexto))

    def _pedir(self, datos=None, ruta="/api/pin", metodo=None):
        cuerpo = None if datos is None else json.dumps(datos).encode()
        peticion = urllib.request.Request(self.url + ruta, cuerpo, self.cabeceras, method=metodo)
        try:
            with self.abridor.open(peticion, timeout=40) as respuesta:
                datos = json.load(respuesta)
            if not isinstance(datos, dict):
                raise ValueError("respuesta inesperada")
            return datos
        except urllib.error.HTTPError as error:
            motivo = tr('wrong username or password') if error.code == 401 else f"error {error.code}"
            raise ErrorSunshine(f"{tr('Sunshine replied')}: {motivo}", error.code) from error
        except (OSError, ValueError, http.client.HTTPException) as error:
            raise ErrorSunshine(tr('Cannot reach Sunshine. Is it running?')) from error

    def pendientes(self):
        return self._pedir().get("pairings", [])

    def cancelar(self, id_solicitud):
        respuesta = self._pedir({"pairing_id": id_solicitud}, metodo="DELETE")
        return str(respuesta.get("status")).lower() == "true"

    def cancelar_pendientes(self):
        """Cancels all half-done requests and returns how many were removed."""
        return sum(self.cancelar(p["id"]) for p in self.pendientes() if p.get("id"))

    def cerrar_app(self):
        self._pedir({}, "/api/apps/close")

    def clientes(self):
        return self._pedir(ruta="/api/clients/list").get("named_certs", [])

    def desemparejar(self, uuid):
        respuesta = self._pedir({"uuid": uuid}, "/api/clients/unpair")
        if str(respuesta.get("status")).lower() != "true":
            raise ErrorSunshine(tr('Sunshine could not unpair that device'))

    def enviar_pin(self, id_solicitud, pin, nombre):
        respuesta = self._pedir({"pairing_id": id_solicitud, "pin": pin, "name": nombre})
        return str(respuesta.get("status")).lower() == "true"
