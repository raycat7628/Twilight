"""Two doors: panel (this PC only) and phone (Tailscale only, with token)."""
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import segno

from . import devices, views
from .pairing_request import Buzon, Solicitud, elegir_pendiente
from .sunshine import ErrorSunshine

RESULTADOS = {
    "pendiente": ('Approve on the PC', 'Waiting for your answer.'),
    "enviando": ('Pairing', 'One moment.'),
    "ok": ('Paired', 'Go back to Moonlight.'),
    "fallo": ('Pairing failed', 'Try again from Moonlight and scan the new QR.'),
    "caducada": ('The request expired', 'Try again from Moonlight and scan the new QR.'),
    "rechazada": ('Rejected on the PC', ""),
}


class _Base(BaseHTTPRequestHandler):
    timeout = 10  # a hung connection must not hold a thread forever

    def responder(self, cuerpo, estado=200):
        datos = cuerpo.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(datos)

    def redirigir(self, ruta):
        # Redirect after a POST: reloading the page does not resend the form.
        self.send_response(303)
        self.send_header("Location", ruta)
        self.end_headers()

    def campos(self):
        try:
            largo = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return {}
        if not 0 < largo <= 1000:  # our forms are tiny
            return {}
        texto = self.rfile.read(largo).decode("utf-8", "replace")
        return {k: v[0] for k, v in parse_qs(texto).items()}

    def log_message(self, *args):
        pass


def crear_servidores(sesion, sunshine, nombre, ip, puerto):
    url_base = f"http://{nombre}:{puerto}/p/"
    buzon = Buzon()
    secreto = secrets.token_urlsafe(16)  # stops another website from "clicking" Approve for you

    def resolver(id_solicitud, aprobar):
        """Approves or rejects. Used by the window and the web panel."""
        s = buzon.tomar(id_solicitud)
        if not s:
            return None
        try:
            if not aprobar:
                s.estado = "rechazada"
                sunshine.cancelar(s.id)  # otherwise Sunshine leaves it hanging
            else:
                # First remove this device's old entry (avoids duplicates).
                devices.borrar_antiguos(sunshine, s.ip)
                ok = sunshine.enviar_pin(s.id, s.pin, devices.etiqueta(s.nombre, s.ip, s.tipo))
                s.estado = "ok" if ok else "fallo"
        except ErrorSunshine as error:
            print(error)
            if aprobar:
                s.estado = "fallo"
        s.pin = ""  # do not keep the PIN longer than needed
        print(f"Request from {s.ip}: {s.estado}")
        return s.estado

    class Panel(_Base):
        def host_correcto(self):
            return self.headers.get("Host") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}")

        def do_GET(self):
            if not self.host_correcto() or self.path != "/":
                return self.responder("Forbidden", 403)
            s = buzon.ver()
            if s and s.estado == "pendiente":
                return self.responder(views.panel_aprobar(s, secreto))
            url = url_base + sesion.token_actual()[0]
            qr = segno.make(url).svg_data_uri(scale=6, border=4, light="white")
            self.responder(views.panel_qr(qr, url))

        def do_POST(self):
            datos = self.campos()
            if not self.host_correcto() or datos.get("secreto") != secreto:
                return self.responder("Forbidden", 403)
            resolver(datos.get("id"), datos.get("accion") == "aprobar")
            self.redirigir("/")

    class Movil(_Base):
        def do_GET(self):
            token = self.path.removeprefix("/p/")
            s = buzon.ver()
            # Only the same device sees the result, even if the token is already used.
            if s and s.token == token and s.ip == self.client_address[0]:
                recarga = 2 if s.estado in ("pendiente", "enviando") else 0
                return self.responder(views.mensaje(*RESULTADOS[s.estado], recarga=recarga))
            if sesion.es_valido(token):
                return self.responder(views.formulario(nombre, token))
            self.caducado()

        def do_POST(self):
            token = self.path.removeprefix("/p/")
            if not sesion.es_valido(token):
                return self.caducado()
            datos = self.campos()
            pin = datos.get("pin", "")
            apodo = devices.limpiar(datos.get("nombre", ""))
            movil = self.client_address[0]
            if not sesion.gastar_intento():
                return self.caducado()
            aviso = 'The PIN is 4 digits.'
            if re.fullmatch(r"[0-9]{4}", pin):
                try:
                    p = elegir_pendiente(sunshine.pendientes(), movil)
                    if not p:
                        aviso = 'Sunshine cannot see your request. Select the PC in Moonlight again.'
                    elif buzon.dejar(Solicitud(token, p["id"], apodo or p.get("name", 'Device'),
                                               movil, pin, time.monotonic(),
                                               tipo=datos.get("tipo", ""))):
                        sesion.renovar()  # one QR = one request
                        return self.redirigir(self.path)
                    else:
                        aviso = 'Another request is waiting on the PC.'
                except ErrorSunshine as error:
                    aviso = str(error)
            self.responder(views.formulario(nombre, token, aviso))

        def caducado(self):
            self.responder(views.mensaje('This QR is no longer valid',
                                          'Scan the one now shown on the PC.'), 403)

    panel = ThreadingHTTPServer(("127.0.0.1", puerto), Panel)
    # What the window needs to show the QR and approve without a browser.
    panel.buzon, panel.resolver = buzon, resolver
    panel.url = lambda: url_base + sesion.token_actual()[0]
    return (panel, ThreadingHTTPServer((ip, puerto), Movil))
