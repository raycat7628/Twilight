import http.client, re, tempfile, threading, unittest
from pathlib import Path
from urllib.parse import urlencode

from twilightpair.pairing_request import Solicitud
from twilightpair.server import crear_servidores
from twilightpair.session import Sesion
from twilightpair.trusted import Alta, Confianza


class Falso:
    def __init__(self):
        self.pines = []

    def clientes(self):
        return []

    def enviar_pin(self, ident, pin, nombre):
        self.pines.append(pin)
        return True


class TrustedTest(unittest.TestCase):
    def test_full_flow(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        confianza, sunshine = Confianza(Path(carpeta.name) / "t.json"), Falso()
        panel, movil = crear_servidores(Sesion(300), sunshine, "pc", "127.0.0.2", 47123, confianza)
        panel.abierto = False
        threading.Thread(target=movil.serve_forever, args=(0.05,), daemon=True).start()
        self.addCleanup(panel.server_close)
        self.addCleanup(movil.server_close)
        self.addCleanup(movil.shutdown)

        def pedir(ruta, datos=None, cookie="", host="pc:47123"):
            c = http.client.HTTPConnection("127.0.0.2", 47123, timeout=5)
            c.request("POST" if datos is not None else "GET", ruta,
                      None if datos is None else urlencode(datos), {"Host": host, "Cookie": cookie})
            r = c.getresponse()
            salida = r.status, r.read().decode(), (r.getheader("Set-Cookie") or "").split(";")[0]
            c.close()
            return salida

        a = panel.alta = Alta()
        cookie = pedir(f"/alta/{a.token}", {"nombre": "movil"})[2]
        self.assertEqual(pedir("/c/", cookie=cookie)[0], 403)  # not confirmed yet
        self.assertEqual(pedir(f"/alta/{a.token}", {"nombre": "other"})[0], 403)
        a.resolver(True, confianza)
        estado, html, _ = pedir("/c/", cookie=cookie)
        self.assertEqual(estado, 200)
        secreto = re.search(r'name="secreto" value="(\w+)"', html)[1]
        ruta = "/p/" + panel.url().rsplit("/", 1)[1]
        self.assertEqual(pedir(ruta)[0], 403)  # QR off
        pedir("/c/", {"accion": "activar", "secreto": secreto}, cookie)
        self.assertEqual(pedir("/p/" + panel.url().rsplit("/", 1)[1])[0], 200)
        panel.buzon.dejar(Solicitud("t", "abc", "Laptop", "100.1.1.1", "1234", 10 ** 12))
        orden = {"accion": "aprobar", "id": "abc", "secreto": secreto}
        self.assertEqual(pedir("/c/", orden)[0], 403)
        self.assertEqual(pedir("/c/", orden, cookie, "evil:47123")[0], 403)
        self.assertEqual(sunshine.pines, [])
        pedir("/c/", orden, cookie)
        self.assertEqual(sunshine.pines, ["1234"])
        clave = cookie.split("=")[1]
        self.assertIsNone(confianza.reconocer(clave, "100.9.9.9"))
        confianza.revocar(confianza.lista()[0]["id"])
        self.assertEqual(pedir("/c/", cookie=cookie)[0], 403)
