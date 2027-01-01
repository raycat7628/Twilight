import unittest

from beamqr import llavero


class Falso(dict):
    def set_password(self, s, c, v):
        self[s, c] = v

    def get_password(self, s, c):
        return self.get((s, c))

    def delete_password(self, s, c):
        del self[s, c]


class PruebaLlavero(unittest.TestCase):
    def test_guardar_leer_y_olvidar(self):
        almacen = Falso()
        llavero.guardar(almacen, "ana", "clave:ñ")
        self.assertEqual(llavero.leer(almacen), ("ana", "clave:ñ"))
        llavero.olvidar(almacen)
        llavero.olvidar(almacen)
        self.assertIsNone(llavero.leer(almacen))


if __name__ == "__main__":
    unittest.main()
