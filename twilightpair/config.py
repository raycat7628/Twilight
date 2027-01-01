"""Settings in one place, so there are no "magic" numbers all over the code."""
import sys

LINUX = sys.platform.startswith("linux")
SISTEMA = "Linux" if LINUX else "Windows"
REPO = "raycat7628/TwilightPair"  # updates come from here
VERSION = "4.1.1"  # 1.0 Windows, 2.0 Linux, 3.0 new interface; +0.1 per delivery
PUERTO = 8765
CADUCIDAD_SEGUNDOS = 5 * 60  # short, in case someone photographs the QR
SUNSHINE_URL = "https://127.0.0.1:47990"  # always local: the password never leaves the PC
