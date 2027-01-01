"""Ajustes en un solo sitio: así no hay números "mágicos" repartidos por el código."""
import sys

LINUX = sys.platform.startswith("linux")
SISTEMA = "Linux" if LINUX else "Windows"
REPO = "raycat7628/TwilightPair"  # de aquí salen las actualizaciones
VERSION = "3.4"  # 1.0 Windows, 2.0 Linux, 3.0 interfaz nueva; +0.1 por entrega
PUERTO = 8765
CADUCIDAD_SEGUNDOS = 5 * 60  # corta, por si alguien fotografía el QR
SUNSHINE_URL = "https://127.0.0.1:47990"  # siempre local: la contraseña no sale del PC
