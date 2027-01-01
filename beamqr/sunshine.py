"""Habla con la API de Sunshine de este mismo PC."""
import base64
import http.client
import json
import ssl
import urllib.error
import urllib.request

from .idiomas import tr


class ErrorSunshine(Exception):
    def __init__(self, mensaje, codigo=None):
        super().__init__(mensaje)
        self.codigo = codigo  # código HTTP, si lo hubo


class Sunshine:
    def __init__(self, url, usuario, clave):
        self.url = url
        credencial = base64.b64encode(f"{usuario}:{clave}".encode()).decode()
        self.cabeceras = {"Authorization": f"Basic {credencial}",
                          "Content-Type": "application/json"}
        # Sunshine usa un certificado propio. Solo dejamos de verificarlo porque
        # config.py apunta a 127.0.0.1; con otro equipo esto sería inseguro.
        contexto = ssl._create_unverified_context()
        # ProxyHandler({}): la contraseña nunca debe pasar por un proxy.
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
            motivo = tr("usuario o contraseña incorrectos") if error.code == 401 else f"error {error.code}"
            raise ErrorSunshine(f"{tr('Sunshine respondió')}: {motivo}", error.code) from error
        except (OSError, ValueError, http.client.HTTPException) as error:
            raise ErrorSunshine(tr("No puedo hablar con Sunshine. ¿Está abierto?")) from error

    def pendientes(self):
        return self._pedir().get("pairings", [])

    def cancelar(self, id_solicitud):
        respuesta = self._pedir({"pairing_id": id_solicitud}, metodo="DELETE")
        return str(respuesta.get("status")).lower() == "true"

    def cancelar_pendientes(self):
        """Anula todas las solicitudes a medias y devuelve cuántas ha quitado."""
        return sum(self.cancelar(p["id"]) for p in self.pendientes() if p.get("id"))

    def clientes(self):
        return self._pedir(ruta="/api/clients/list").get("named_certs", [])

    def desemparejar(self, uuid):
        respuesta = self._pedir({"uuid": uuid}, "/api/clients/unpair")
        if str(respuesta.get("status")).lower() != "true":
            raise ErrorSunshine(tr("Sunshine no pudo desemparejar ese dispositivo"))

    def enviar_pin(self, id_solicitud, pin, nombre):
        respuesta = self._pedir({"pairing_id": id_solicitud, "pin": pin, "name": nombre})
        return str(respuesta.get("status")).lower() == "true"
