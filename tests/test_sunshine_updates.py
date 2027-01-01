import unittest
from types import SimpleNamespace

from twilightpair import sunshine_updates


def falso(salida, codigo=0):
    return lambda *a, **k: SimpleNamespace(stdout=salida, returncode=codigo)


class PruebaActualizaciones(unittest.TestCase):
    def test_tres_respuestas_posibles(self):
        hay = sunshine_updates.hay_actualizacion
        self.assertTrue(hay(falso("Sunshine LizardByte.Sunshine 1 2")))
        self.assertFalse(hay(falso("nada", 0x8A150014)))
        self.assertIsNone(hay(falso("error", 1)))


if __name__ == "__main__":
    unittest.main()
