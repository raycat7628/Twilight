import unittest

from beamqr import dispositivos


class PruebaDispositivos(unittest.TestCase):
    def test_solo_borra_el_movil_que_se_empareja(self):
        quitados = []

        class Falso:
            def clientes(self):
                return [{"uuid": "a", "name": dispositivos.etiqueta("roth", "100.0.0.1")},
                        {"uuid": "b", "name": dispositivos.etiqueta("roth", "100.0.0.10")},
                        {"uuid": "c", "name": "tablet"}]

            def desemparejar(self, uuid):
                quitados.append(uuid)

        dispositivos.borrar_antiguos(Falso(), "100.0.0.1")
        self.assertEqual(quitados, ["a"])

    def test_el_nombre_se_limpia_y_se_muestra_sin_marca(self):
        self.assertEqual(dispositivos.limpiar("  Mi [móvil]\n "), "Mi móvil")
        marcado = dispositivos.etiqueta("Mi móvil", "100.0.0.1")
        self.assertEqual(dispositivos.visible(marcado), "Mi móvil · 100.0.0.1")


if __name__ == "__main__":
    unittest.main()
