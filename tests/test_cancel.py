import unittest

from twilightpair.pairing_request import Buzon, Solicitud
from twilightpair.sunshine import Sunshine


class PruebaCancelar(unittest.TestCase):
    def test_libera_el_buzon(self):
        buzon = Buzon(reloj=lambda: 0)
        buzon.dejar(Solicitud("t", "a", "n", "ip", "1234", 0))
        buzon.cancelar()
        self.assertTrue(buzon.dejar(Solicitud("t2", "b", "n", "ip", "1234", 0)))

    def test_cancela_todas_en_sunshine(self):
        pedidas = []

        def pedir(datos=None, ruta="/api/pin", metodo=None):
            if metodo == "DELETE":
                pedidas.append(datos["pairing_id"])
                return {"status": True}
            return {"pairings": [{"id": "a"}, {"id": "b"}]}

        sunshine = Sunshine("https://127.0.0.1:1", "u", "c")
        sunshine._pedir = pedir
        self.assertEqual(sunshine.cancelar_pendientes(), 2)
        self.assertEqual(pedidas, ["a", "b"])
