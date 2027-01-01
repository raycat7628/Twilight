"""Emergency tools: reinstall Sunshine from scratch, or bring back a backup."""
import ctypes
import tempfile
import time
from datetime import datetime
from pathlib import Path

from . import config, i18n, linux

FOLDER = Path.home() / "TwilightPair-backups"  # holds secrets: it never leaves this PC
SCRIPT = Path(__file__).with_name("reset.ps1")


def new_backup_path():
    FOLDER.mkdir(mode=0o700, exist_ok=True)
    return FOLDER / f"sunshine-{datetime.now():%Y%m%d-%H%M%S}.{'tar.gz' if config.LINUX else 'zip'}"


def run(action, backup):
    """action is "reset" or "restore". True only if every step worked."""
    if config.LINUX:
        return linux.en_terminal(action, str(backup))
    with tempfile.TemporaryDirectory() as folder:
        result = Path(folder) / "code"
        arguments = (f'-NoProfile -ExecutionPolicy Bypass -File "{SCRIPT}" -Action {action} '
                     f'-Backup "{backup}" -Result "{result}" -Language {i18n.current}')
        # Only this script runs as administrator, never the whole app.
        if ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", arguments, None, 1) <= 32:
            return False
        limit = time.monotonic() + 1800
        while time.monotonic() < limit:
            if result.is_file() and (code := result.read_text(encoding="utf-8-sig").strip()):
                return code == "0"
            time.sleep(1)
    return False
