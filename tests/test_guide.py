import unittest

from twilightpair import guide


class PruebaGuia(unittest.TestCase):
    def test_distingue_falta_de_sesion(self):
        self.assertEqual(guide.estado_tailscale({"BackendState": "NeedsLogin"}), "sin_sesion")
        self.assertEqual(guide.estado_tailscale({"BackendState": "Stopped"}), "parado")
        self.assertIn(("tailscale", "sin_sesion"), guide.PASOS)


if __name__ == "__main__":
    unittest.main()
