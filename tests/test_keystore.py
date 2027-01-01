import unittest

from twilightpair import keystore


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
        keystore.guardar(almacen, "alice", "secret:ñ")
        self.assertEqual(keystore.leer(almacen), ("alice", "secret:ñ"))
        keystore.olvidar(almacen)
        keystore.olvidar(almacen)
        self.assertIsNone(keystore.leer(almacen))


if __name__ == "__main__":
    unittest.main()
