import unittest

from twilightpair import i18n


class LanguageMenuTest(unittest.TestCase):
    def test_menu_offers_only_languages(self):
        self.assertEqual(sorted(i18n.LANGUAGES), ["en", "es"])
        self.assertEqual(i18n.ES["Advanced settings"], "Ajustes avanzados")


if __name__ == "__main__":
    unittest.main()
