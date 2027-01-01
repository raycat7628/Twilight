import unittest

from twilightpair import devices


class PruebaDispositivos(unittest.TestCase):
    def test_solo_borra_el_movil_que_se_empareja(self):
        quitados = []

        class Falso:
            def clientes(self):
                return [{"uuid": "a", "name": devices.etiqueta("roth", "100.0.0.1")},
                        {"uuid": "b", "name": devices.etiqueta("roth", "100.0.0.10")},
                        {"uuid": "c", "name": "tablet"}]

            def desemparejar(self, uuid):
                quitados.append(uuid)

        devices.borrar_antiguos(Falso(), "100.0.0.1")
        self.assertEqual(quitados, ["a"])

    def test_el_nombre_se_limpia_y_se_muestra_sin_marca(self):
        self.assertEqual(devices.limpiar("  My [phone]\n "), "My phone")
        marcado = devices.etiqueta("My phone", "100.0.0.1")
        self.assertEqual(devices.visible(marcado), "My phone · 100.0.0.1")


if __name__ == "__main__":
    unittest.main()
