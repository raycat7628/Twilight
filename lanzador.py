import os
import sys

# El ejecutable de PyInstaller cambia LD_LIBRARY_PATH; sin restaurarlo, los programas
# del sistema que lanzamos (pacman, la terminal...) podrían cargar librerías equivocadas.
if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    os.environ.pop("LD_LIBRARY_PATH", None)
    if original is not None:
        os.environ["LD_LIBRARY_PATH"] = original

from beamqr.gui import main

main()
