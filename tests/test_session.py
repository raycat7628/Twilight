import unittest

from twilightpair.session import Sesion


class PruebaSesion(unittest.TestCase):
    def setUp(self):
        self.ahora = 0  # fake clock moved by hand
        self.sesion = Sesion(300, reloj=lambda: self.ahora)

    def test_token_correcto_e_incorrecto(self):
        token, _ = self.sesion.token_actual()
        self.assertTrue(self.sesion.es_valido(token))
        self.assertFalse(self.sesion.es_valido("inventado"))

    def test_caduca_y_se_renueva(self):
        viejo, _ = self.sesion.token_actual()
        self.ahora = 300
        self.assertFalse(self.sesion.es_valido(viejo))
        self.assertNotEqual(viejo, self.sesion.token_actual()[0])

    def test_limite_de_intentos(self):
        token, _ = self.sesion.token_actual()
        for _ in range(5):
            self.assertTrue(self.sesion.gastar_intento())
        self.assertFalse(self.sesion.gastar_intento())
        self.assertFalse(self.sesion.es_valido(token))


if __name__ == "__main__":
    unittest.main()
