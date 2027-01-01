"""Pre-screen: closes once Tailscale and Sunshine are ready."""
import secrets
import threading
import webbrowser
from http.server import ThreadingHTTPServer

from . import config, elevation, diagnostics, installer, linux, views
from .server import _Base


def preparar(forzar=False):
    if not forzar and set(diagnostics.revisar().values()) == {"listo"}:
        return  # all good: do not bother the user

    puerto = config.PUERTO
    secreto = secrets.token_urlsafe(16)
    tarea = {"ocupado": False, "aviso": ""}
    cerrojo = threading.Lock()

    def instalar(programa):
        ok = (linux.instalar if config.LINUX else installer.instalar)(programa)
        tarea["aviso"] = ("Installation finished." if ok else
                          "The installation did not finish. Check the app window.")
        tarea["ocupado"] = False

    class Asistente(_Base):
        def permitido(self):
            return self.headers.get("Host") in (f"127.0.0.1:{puerto}", f"localhost:{puerto}")

        def do_GET(self):
            if not self.permitido():
                return self.responder("Forbidden", 403)
            self.responder(views.asistente(diagnostics.revisar(), secreto, **tarea))

        def do_POST(self):
            datos = self.campos()
            if not self.permitido() or datos.get("secreto") != secreto:
                return self.responder("Forbidden", 403)
            accion = datos.get("accion")
            estados = diagnostics.revisar()
            if accion == "continue" and set(estados.values()) == {"listo"}:
                self.responder(views.mensaje("All set",
                               "Type your Sunshine username in the app window."))
                return threading.Thread(target=servidor.shutdown).start()
            if accion == "setup":
                tarea["aviso"] = ("Follow the instructions in the new window."
                                  if (linux.configurar if config.LINUX else elevation.lanzar)(puerto) else "Permission was not granted.")
            if estados.get(accion) == "falta":
                with cerrojo:  # one installation at a time, even on double click
                    if not tarea["ocupado"]:
                        tarea.update(ocupado=True, aviso="")
                        threading.Thread(target=instalar, args=(accion,), daemon=True).start()
            self.redirigir("/")

    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Asistente)
    direccion = f"http://127.0.0.1:{puerto}/"
    print(f"Wizard: {direccion}")
    webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    finally:
        servidor.server_close()
