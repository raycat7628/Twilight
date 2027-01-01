"""Dos puertas: panel (solo este PC) y móvil (solo Tailscale, con token)."""
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

import segno

from . import dispositivos, vistas
from .solicitud import Buzon, Solicitud, elegir_pendiente
from .sunshine import ErrorSunshine

RESULTADOS = {
    "pendiente": ("Aprueba en el PC", "Esperando tu respuesta."),
    "enviando": ("Emparejando", "Un momento."),
    "ok": ("Emparejado", "Vuelve a Moonlight."),
    "fallo": ("No se pudo emparejar", "Repite desde Moonlight y escanea el QR nuevo."),
    "caducada": ("La solicitud caducó", "Repite desde Moonlight y escanea el QR nuevo."),
    "rechazada": ("Rechazado en el PC", ""),
}


class _Base(BaseHTTPRequestHandler):
    timeout = 10  # una conexión colgada no debe ocupar un hilo para siempre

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
        # Tras un POST redirigimos: recargar la página no reenvía el formulario.
        self.send_response(303)
        self.send_header("Location", ruta)
        self.end_headers()

    def campos(self):
        try:
            largo = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return {}
        if not 0 < largo <= 1000:  # nuestros formularios son diminutos
            return {}
        texto = self.rfile.read(largo).decode("utf-8", "replace")
        return {k: v[0] for k, v in parse_qs(texto).items()}

    def log_message(self, *args):
        pass


def crear_servidores(sesion, sunshine, nombre, ip, puerto):
    url_base = f"http://{nombre}:{puerto}/p/"
    buzon = Buzon()
    secreto = secrets.token_urlsafe(16)  # impide que otra web "pulse" Aprobar por ti

    def resolver(id_solicitud, aprobar):
        """Aprueba o rechaza. Lo usan la ventana y el panel web."""
        s = buzon.tomar(id_solicitud)
        if not s:
            return None
        try:
            if not aprobar:
                s.estado = "rechazada"
                sunshine.cancelar(s.id)  # si no, Sunshine la deja colgada
            else:
                # Primero quitamos el registro viejo de este móvil (evita duplicados).
                dispositivos.borrar_antiguos(sunshine, s.ip)
                ok = sunshine.enviar_pin(s.id, s.pin, dispositivos.etiqueta(s.nombre, s.ip, s.tipo))
                s.estado = "ok" if ok else "fallo"
        except ErrorSunshine as error:
            print(error)
            if aprobar:
                s.estado = "fallo"
        s.pin = ""  # no guardar el PIN más de lo necesario
        print(f"Solicitud de {s.ip}: {s.estado}")
        return s.estado

    class Panel(_Base):
        def host_correcto(self):
            return self.headers.get("Host") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}")

        def do_GET(self):
            if not self.host_correcto() or self.path != "/":
                return self.responder("Prohibido", 403)
            s = buzon.ver()
            if s and s.estado == "pendiente":
                return self.responder(vistas.panel_aprobar(s, secreto))
            url = url_base + sesion.token_actual()[0]
            qr = segno.make(url).svg_data_uri(scale=6, border=4, light="white")
            self.responder(vistas.panel_qr(qr, url))

        def do_POST(self):
            datos = self.campos()
            if not self.host_correcto() or datos.get("secreto") != secreto:
                return self.responder("Prohibido", 403)
            resolver(datos.get("id"), datos.get("accion") == "aprobar")
            self.redirigir("/")

    class Movil(_Base):
        def do_GET(self):
            token = self.path.removeprefix("/p/")
            s = buzon.ver()
            # El resultado solo lo ve el mismo móvil, aunque el token ya esté usado.
            if s and s.token == token and s.ip == self.client_address[0]:
                recarga = 2 if s.estado in ("pendiente", "enviando") else 0
                return self.responder(vistas.mensaje(*RESULTADOS[s.estado], recarga=recarga))
            if sesion.es_valido(token):
                return self.responder(vistas.formulario(nombre, token))
            self.caducado()

        def do_POST(self):
            token = self.path.removeprefix("/p/")
            if not sesion.es_valido(token):
                return self.caducado()
            datos = self.campos()
            pin = datos.get("pin", "")
            apodo = dispositivos.limpiar(datos.get("nombre", ""))
            movil = self.client_address[0]
            if not sesion.gastar_intento():
                return self.caducado()
            aviso = "El PIN son 4 números."
            if re.fullmatch(r"[0-9]{4}", pin):
                try:
                    p = elegir_pendiente(sunshine.pendientes(), movil)
                    if not p:
                        aviso = "Sunshine no ve tu solicitud. Selecciona el PC en Moonlight otra vez."
                    elif buzon.dejar(Solicitud(token, p["id"], apodo or p.get("name", "Dispositivo"),
                                               movil, pin, time.monotonic(),
                                               tipo=datos.get("tipo", ""))):
                        sesion.renovar()  # un QR = una solicitud
                        return self.redirigir(self.path)
                    else:
                        aviso = "Hay otra solicitud esperando en el PC."
                except ErrorSunshine as error:
                    aviso = str(error)
            self.responder(vistas.formulario(nombre, token, aviso))

        def caducado(self):
            self.responder(vistas.mensaje("Este QR ya no sirve",
                                          "Escanea el que aparece ahora en el PC."), 403)

    panel = ThreadingHTTPServer(("127.0.0.1", puerto), Panel)
    # Lo que necesita la ventana para mostrar el QR y aprobar sin navegador.
    panel.buzon, panel.resolver = buzon, resolver
    panel.url = lambda: url_base + sesion.token_actual()[0]
    return (panel, ThreadingHTTPServer((ip, puerto), Movil))
