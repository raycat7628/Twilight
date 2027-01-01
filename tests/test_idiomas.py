import unittest

from beamqr import idiomas


class PruebaIdiomas(unittest.TestCase):
    def test_traduce_solo_en_ingles(self):
        antes = idiomas.actual
        self.addCleanup(setattr, idiomas, "actual", antes)
        idiomas.actual = "en"
        self.assertEqual(idiomas.tr("Aprobar"), "Approve")
        idiomas.actual = "es"
        self.assertEqual(idiomas.tr("Aprobar"), "Aprobar")


if __name__ == "__main__":
    unittest.main()
