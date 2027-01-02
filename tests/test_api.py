import json
import threading
import unittest
import urllib.request

from twilightpair.server import crear_servidores
from twilightpair.session import Sesion


class FakeSunshine:
    def pendientes(self):
        return [{"address": "127.0.0.1", "id": "a"}]


class ApiTest(unittest.TestCase):
    def test_request_waits_for_the_host(self):
        session = Sesion(300)
        panel, phone = crear_servidores(session, FakeSunshine(), "127.0.0.1", "127.0.0.1", 0)
        panel.abierto = True
        threading.Thread(target=phone.serve_forever, daemon=True).start()
        self.addCleanup(panel.server_close)
        self.addCleanup(phone.server_close)
        self.addCleanup(phone.shutdown)
        url = f"http://127.0.0.1:{phone.server_port}/api/v1/p/{session.token_actual()[0]}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def call(data=None):
            with opener.open(url, data, timeout=5) as reply:
                return json.load(reply)["state"]

        self.assertEqual(call(), "ready")
        self.assertEqual(call(b"pin=1234&nombre=Phone&tipo=movil"), "pending")
        self.assertEqual(call(), "pending")


if __name__ == "__main__":
    unittest.main()
