import unittest

from beamqr import configurar


class PruebaConfigurar(unittest.TestCase):
    def test_el_guion_existe_y_el_puerto_es_un_numero(self):
        self.assertTrue(configurar.GUION.is_file())
        self.assertTrue(configurar.argumentos(8765).endswith("-Puerto 8765"))
        with self.assertRaises(ValueError):
            configurar.argumentos("1; calc")


if __name__ == "__main__":
    unittest.main()
