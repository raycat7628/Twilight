"""Pantalla previa: se cierra cuando Tailscale y Sunshine están listos."""
import secrets
import threading
import webbrowser
from http.server import ThreadingHTTPServer

from . import config, configurar, diagnostico, instalador, linux, vistas
from .server import _Base


def preparar(forzar=False):
    if not forzar and set(diagnostico.revisar().values()) == {"listo"}:
        return  # todo en orden: no molestamos

    puerto = config.PUERTO
    secreto = secrets.token_urlsafe(16)
    tarea = {"ocupado": False, "aviso": ""}
    cerrojo = threading.Lock()

    def instalar(programa):
        ok = (linux.instalar if config.LINUX else instalador.instalar)(programa)
        tarea["aviso"] = ("Instalación terminada." if ok else
                          "La instalación no se completó. Mira la ventana de Twilight.")
        tarea["ocupado"] = False

    class Asistente(_Base):
        def permitido(self):
            return self.headers.get("Host") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}")

        def do_GET(self):
            if not self.permitido():
                return self.responder("Prohibido", 403)
            self.responder(vistas.asistente(diagnostico.revisar(), secreto, **tarea))

        def do_POST(self):
            datos = self.campos()
            if not self.permitido() or datos.get("secreto") != secreto:
                return self.responder("Prohibido", 403)
            accion = datos.get("accion")
            estados = diagnostico.revisar()
            if accion == "continuar" and set(estados.values()) == {"listo"}:
                self.responder(vistas.mensaje("Todo listo",
                               "Escribe tu usuario de Sunshine en la ventana de Twilight."))
                return threading.Thread(target=servidor.shutdown).start()
            if accion == "configurar":
                tarea["aviso"] = ("Sigue las instrucciones de la ventana nueva."
                                  if (linux.configurar if config.LINUX else configurar.lanzar)(puerto) else "No se concedió el permiso.")
            if estados.get(accion) == "falta":
                with cerrojo:  # una instalación cada vez, aunque haya doble clic
                    if not tarea["ocupado"]:
                        tarea.update(ocupado=True, aviso="")
                        threading.Thread(target=instalar, args=(accion,), daemon=True).start()
            self.redirigir("/")

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Asistente)
    direccion = f"http://127.0.0.1:{puerto}/"
    print(f"Asistente: {direccion}")
    webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
