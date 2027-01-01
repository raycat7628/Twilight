import unittest
from types import SimpleNamespace

from beamqr import instalador
from beamqr.diagnostico import clasificar


class PruebaInstalacion(unittest.TestCase):
    def test_estados(self):
        self.assertEqual(clasificar(False, False), "falta")
        self.assertEqual(clasificar(True, False), "parado")
        self.assertEqual(clasificar(True, True), "listo")

    def test_pide_el_paquete_exacto(self):
        pedidas = []
        falso = lambda orden: pedidas.append(orden) or SimpleNamespace(returncode=0)
        self.assertTrue(instalador.instalar("sunshine", ejecutar=falso))
        self.assertIn("LizardByte.Sunshine", pedidas[0])


if __name__ == "__main__":
    unittest.main()
