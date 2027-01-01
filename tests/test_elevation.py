import unittest

from twilightpair import elevation


class PruebaConfigurar(unittest.TestCase):
    def test_el_guion_existe_y_el_puerto_es_un_numero(self):
        self.assertTrue(elevation.GUION.is_file())
        self.assertTrue(elevation.argumentos(8765).endswith("-Puerto 8765"))
        with self.assertRaises(ValueError):
            elevation.argumentos("1; calc")


if __name__ == "__main__":
    unittest.main()
