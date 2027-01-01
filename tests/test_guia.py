import unittest

from beamqr import guia


class PruebaGuia(unittest.TestCase):
    def test_distingue_falta_de_sesion(self):
        self.assertEqual(guia.estado_tailscale({"BackendState": "NeedsLogin"}), "sin_sesion")
        self.assertEqual(guia.estado_tailscale({"BackendState": "Stopped"}), "parado")
        self.assertIn(("tailscale", "sin_sesion"), guia.PASOS)


if __name__ == "__main__":
    unittest.main()
