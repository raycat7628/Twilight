"""Two doors: panel (this PC only) and phone (Tailscale only, with token)."""
import hmac
import json
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import segno

from . import devices, views
from .pairing_request import Buzon, Solicitud, elegir_pendiente
from .sunshine import ErrorSunshine
from .trusted import DIAS, huella
from . import config

RESULTADOS = {
    "pendiente": ('Approve on the PC', 'Waiting for your answer.'),
    "enviando": ('Pairing', 'One moment.'),
    "ok": ('Paired', 'Go back to Moonlight.'),
    "fallo": ('Pairing failed', 'Try again from Moonlight and scan the new QR.'),
    "caducada": ('The request expired', 'Try again from Moonlight and scan the new QR.'),
    "rechazada": ('Rejected on the PC', ""),
}


ESTADOS_API = {"pendiente": "pending", "enviando": "pairing", "ok": "paired",
               "fallo": "failed", "rechazada": "rejected", "caducada": "expired"}


class _Base(BaseHTTPRequestHandler):
    timeout = 10  # a hung connection must not hold a thread forever

    def responder(self, cuerpo, estado=200, cookie=""):
        datos = cuerpo.encode("utf-8")
        self.send_response(estado)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Frame-Options", "DENY")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(datos)

    def redirigir(self, ruta, cookie=""):
        # Redirect after a POST: reloading the page does not resend the form.
        self.send_response(303)
        self.send_header("Location", ruta)
        if cookie:
            self.send_header("Set-Cookie", cookie)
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


def crear_servidores(sesion, sunshine, nombre, ip, puerto, confianza=None):
    # The Tailscale IP works even when a phone cannot resolve names.
    url_base = f"http://{ip}:{puerto}/p/"
    buzon = Buzon()
    secreto = secrets.token_urlsafe(16)  # stops another website from "clicking" Approve for you

    def resolver(id_solicitud, aprobar):
        """Approves or rejects. Used by the window and the web panel."""
        sunshine = panel.sunshine
        s = buzon.tomar(id_solicitud) if sunshine else None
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

    def activo():  # QR window of the PC, or switched on by a trusted device
        return panel.abierto or time.monotonic() < panel.hasta

    csrf_clave = secrets.token_bytes(32)

    class Movil(_Base):
        def clave(self):
            for parte in self.headers.get("Cookie", "").split(";"):
                k, _, v = parte.strip().partition("=")
                if k == "tw_trusted":
                    return v
            return ""

        def cookie(self, clave):  # no "Secure": http inside Tailscale's encryption
            return f"tw_trusted={clave}; Path=/; Max-Age={DIAS * 86400}; HttpOnly; SameSite=Strict"

        def de_confianza(self):
            if confianza and self.headers.get("Host") in (f"{nombre}:{puerto}", f"{ip}:{puerto}"):
                return confianza.reconocer(self.clave(), self.client_address[0])

        def csrf(self, d):
            return hmac.new(csrf_clave, d["hash"].encode(), "sha256").hexdigest()

        def confiado(self):
            d = self.de_confianza()
            if not d:
                return self.responder(views.mensaje('This device is not trusted'), 403)
            s = buzon.ver()
            if s and s.estado == "pendiente":
                pagina = views.panel_aprobar(s, self.csrf(d), "/c/", 5)
            else:
                url = url_base + sesion.token_actual()[0] if activo() else ""
                qr = url and segno.make(url).svg_data_uri(scale=6, border=4, light="white")
                pagina = views.confianza(qr, url, self.csrf(d))
            self.responder(pagina, cookie=self.cookie(self.clave()))

        def ordenar(self):
            d, datos = self.de_confianza(), self.campos()
            if not d or not hmac.compare_digest(datos.get("secreto", "").encode(), self.csrf(d).encode()):
                return self.responder("Forbidden", 403)
            accion = datos.get("accion")
            if accion == "activar" and panel.sunshine:
                if not activo():
                    sesion.renovar()  # an old QR must not come back to life
                panel.hasta = time.monotonic() + config.CADUCIDAD_SEGUNDOS
            elif accion == "apagar":
                panel.hasta = 0
                if not panel.abierto:
                    sesion.renovar()
                    buzon.cancelar()
            elif accion in ("aprobar", "rechazar"):
                resolver(datos.get("id"), accion == "aprobar")
            self.redirigir("/c/")

        def enrolar(self, envio):
            a = panel.alta
            token = self.path.removeprefix("/alta/")
            if not (a and a.vigente() and hmac.compare_digest(token.encode(), a.token.encode())):
                return self.caducado()
            if envio:
                apodo = devices.limpiar(self.campos().get("nombre", ""))
                clave = apodo and a.pedir(apodo, self.client_address[0])
                return self.redirigir(self.path, self.cookie(clave)) if clave else self.caducado()
            if a.estado == "esperando":
                return self.responder(views.formulario_alta(a.token))
            # Only the applicant may see the code.
            if not (a.datos["ip"] == self.client_address[0] and a.datos["hash"] == huella(self.clave())):
                return self.caducado()
            if a.estado == "ok":
                return self.redirigir("/c/")
            if a.estado == "rechazada":
                return self.responder(views.mensaje('Rejected on the PC'))
            self.responder(views.codigo_alta(a.datos["codigo"]))

        def do_GET(self):
            if self.path.startswith("/api/v1/p/"):
                return self.api(False)
            if self.path == "/c/":
                return self.confiado()
            if self.path.startswith("/alta/"):
                return self.enrolar(False)
            token = self.path.removeprefix("/p/")
            s = buzon.ver()
            # Only the same device sees the result, even if the token is already used.
            if s and s.token == token and s.ip == self.client_address[0]:
                recarga = 2 if s.estado in ("pendiente", "enviando") else 0
                return self.responder(views.mensaje(*RESULTADOS[s.estado], recarga=recarga))
            if activo() and sesion.es_valido(token):
                return self.responder(views.formulario(nombre, token))
            self.caducado()

        def do_POST(self):
            if self.path.startswith("/api/v1/p/"):
                return self.api(True)
            if self.path == "/c/":
                return self.ordenar()
            if self.path.startswith("/alta/"):
                return self.enrolar(True)
            token = self.path.removeprefix("/p/")
            if not (activo() and sesion.es_valido(token)):
                return self.caducado()
            aviso = self.solicitar(token, self.campos())
            if aviso is None:
                return self.caducado()
            if not aviso:
                return self.redirigir(self.path)
            self.responder(views.formulario(nombre, token, aviso))

        def solicitar(self, token, datos):
            """Queues a request for approval. "" = queued, None = QR spent, else what went wrong."""
            pin = datos.get("pin", "")
            apodo = devices.limpiar(datos.get("nombre", ""))
            movil = self.client_address[0]
            if not sesion.gastar_intento():
                return None
            if not re.fullmatch(r"[0-9]{4}", pin):
                return 'The PIN is 4 digits.'
            try:
                p = elegir_pendiente(panel.sunshine.pendientes(), movil) if panel.sunshine else None
                if not p:
                    return 'Sunshine cannot see your request. Select the PC in Moonlight again.'
                if not buzon.dejar(Solicitud(token, p["id"], apodo or p.get("name", 'Device'), movil,
                                             pin, time.monotonic(), tipo=datos.get("tipo", ""))):
                    return 'Another request is waiting on the PC.'
            except ErrorSunshine as error:
                return str(error)
            sesion.renovar()  # one QR = one request
            return ""

        # JSON door for our own client app (docs/API.md). Same rules as the web page.
        def json(self, datos, estado=200):
            cuerpo = json.dumps(datos).encode()
            self.send_response(estado)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def api(self, envio):
            token = self.path.removeprefix("/api/v1/p/")
            s = buzon.ver()
            if not envio and s and s.token == token and s.ip == self.client_address[0]:
                return self.json({"state": ESTADOS_API[s.estado]})
            if not (activo() and sesion.es_valido(token)):
                return self.json({"error": "expired"}, 403)
            if not envio:
                return self.json({"app": "twilightpair", "api": 1, "pc": nombre,
                                  "host": ip, "state": "ready"})
            aviso = self.solicitar(token, self.campos())
            if aviso == "":
                return self.json({"state": "pending"})
            self.json({"error": aviso or "expired"}, 400 if aviso else 403)

        def caducado(self):
            self.responder(views.mensaje('This QR is no longer valid',
                                          'Scan the one now shown on the PC.'), 403)

    panel = ThreadingHTTPServer(("127.0.0.1", puerto), Panel)
    # What the window needs to show the QR and approve without a browser.
    panel.buzon, panel.resolver = buzon, resolver
    panel.sunshine, panel.alta, panel.abierto, panel.hasta = sunshine, None, True, 0
    panel.url = lambda: url_base + sesion.token_actual()[0]
    return (panel, ThreadingHTTPServer((ip, puerto), Movil))
