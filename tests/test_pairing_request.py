import time
import unittest

from twilightpair.pairing_request import Buzon, Solicitud, elegir_pendiente


class PruebaSolicitud(unittest.TestCase):
    def test_solo_elige_la_ip_del_movil(self):
        lista = [{"address": "100.1.1.1", "id": "a"}]
        self.assertEqual(elegir_pendiente(lista, "100.1.1.1")["id"], "a")
        self.assertIsNone(elegir_pendiente(lista, "100.2.2.2"))

    def test_solo_se_aprueba_una_vez(self):
        buzon = Buzon()
        buzon.dejar(Solicitud("t", "a", "n", "ip", "1234", time.monotonic()))
        self.assertIsNotNone(buzon.tomar("a"))
        self.assertIsNone(buzon.tomar("a"))

    def test_una_solicitud_vieja_caduca(self):
        ahora = [0]
        buzon = Buzon(reloj=lambda: ahora[0])
        buzon.dejar(Solicitud("t", "a", "n", "ip", "1234", 0))
        ahora[0] = 120
        self.assertIsNone(buzon.tomar("a"))
        self.assertEqual(buzon.ver().pin, "")


if __name__ == "__main__":
    unittest.main()
