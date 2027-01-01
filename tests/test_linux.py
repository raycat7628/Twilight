import unittest
from types import SimpleNamespace
from unittest import mock

from twilightpair import linux


class PruebaLinux(unittest.TestCase):
    def apt(self, instalada, candidata):
        salida = f"sunshine:\n  Installed: {instalada}\n  Candidate: {candidata}\n"
        with mock.patch.object(linux.shutil, "which", return_value=None):
            return linux.hay_actualizacion(lambda *a, **k: SimpleNamespace(stdout=salida, returncode=0))

    def test_apt(self):
        self.assertTrue(self.apt("1.0", "2.0"))
        self.assertFalse(self.apt("2.0", "2.0"))
        self.assertIsNone(self.apt("(none)", "2.0"))

    def test_pacman(self):
        with mock.patch.object(linux.shutil, "which", return_value="/usr/bin/pacman"):
            falso = lambda *a, **k: SimpleNamespace(stdout="sunshine 1-1 -> 2-1\n", returncode=0)
            self.assertTrue(linux.hay_actualizacion(falso))


if __name__ == "__main__":
    unittest.main()
