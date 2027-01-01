import re
import unittest
from pathlib import Path

APP = Path(__file__).parent.parent / "twilightpair"


class AssetsTest(unittest.TestCase):
    def test_every_image_named_in_the_code_exists(self):
        code = "".join(p.read_text(encoding="utf-8") for p in APP.glob("*.py"))
        # Fixed names such as "logo.png" (linux.png is optional and built dynamically).
        for name in re.findall(r'"([\w-]+\.(?:png|ico))"', code):
            self.assertTrue((APP / "assets" / name).is_file(), name)
        for program in ("tailscale", "sunshine"):
            self.assertTrue((APP / "assets" / f"icon_{program}.png").is_file(), program)
        self.assertNotIn('"i_{', code)


if __name__ == "__main__":
    unittest.main()
