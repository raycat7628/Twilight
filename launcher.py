import os
import sys

# The PyInstaller executable changes LD_LIBRARY_PATH; without restoring it, system
# programs we launch (pacman, the terminal...) could load the wrong libraries.
if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
    original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    os.environ.pop("LD_LIBRARY_PATH", None)
    if original is not None:
        os.environ["LD_LIBRARY_PATH"] = original

from twilightpair.gui import main

main()
