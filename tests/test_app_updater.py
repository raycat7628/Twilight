import hashlib
import io
import os
import tempfile
import unittest

from twilightpair import app_updater


class PruebaActualizador(unittest.TestCase):
    def test_compara_versiones_por_partes(self):
        datos = {"tag_name": "v3.10", "assets": [
            {"name": "x", "digest": "sha256:ab", "browser_download_url": "https://a"}]}
        self.assertEqual(app_updater.elegir(datos, "3.9", "x")["version"], "3.10")
        self.assertIsNone(app_updater.elegir(datos, "3.10", "x"))

    def test_solo_sustituye_si_la_huella_coincide(self):
        with tempfile.TemporaryDirectory() as carpeta:
            app = os.path.join(carpeta, "app")
            with open(app, "wb") as f:
                f.write(b"vieja")
            abrir = lambda url: io.BytesIO(b"nueva")
            with self.assertRaises(ValueError):
                app_updater.instalar({"url": "", "sha256": "mal"}, app, abrir, False)
            with open(app, "rb") as f:
                self.assertEqual(f.read(), b"vieja")
            buena = hashlib.sha256(b"nueva").hexdigest()
            app_updater.instalar({"url": "", "sha256": buena}, app, abrir, False)
            with open(app, "rb") as f:
                self.assertEqual(f.read(), b"nueva")


if __name__ == "__main__":
    unittest.main()
