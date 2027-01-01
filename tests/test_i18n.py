import unittest

from twilightpair import i18n


class LanguageTest(unittest.TestCase):
    def test_translates_only_in_spanish(self):
        self.addCleanup(setattr, i18n, "current", i18n.current)
        i18n.current = "es"
        self.assertEqual(i18n.tr("Approve"), "Aprobar")
        i18n.current = "en"
        self.assertEqual(i18n.tr("Approve"), "Approve")


if __name__ == "__main__":
    unittest.main()
