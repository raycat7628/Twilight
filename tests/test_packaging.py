import unittest
from unittest import mock

from twilightpair import app_updater, config


class PackagingTest(unittest.TestCase):
    def test_only_system_installs_are_managed(self):
        with mock.patch.object(config, "LINUX", True), \
             mock.patch.object(app_updater.os.path, "realpath", lambda p: p):
            for ruta in ("/usr/bin/twilightpair", "/opt/twilightpair/TwilightPair"):
                self.assertTrue(app_updater.gestionada(ruta), ruta)
            for ruta in ("/home/a/.local/bin/TwilightPair", "/usr/local/bin/TwilightPair"):
                self.assertFalse(app_updater.gestionada(ruta), ruta)
