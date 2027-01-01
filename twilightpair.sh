#!/usr/bin/env bash
# Runs from source on Arch and Debian. Needs internet the first time.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
if ! python3 -c 'import ensurepip' 2>/dev/null; then
    echo "Missing Python packages. Arch: sudo pacman -S python"
    echo "Debian: sudo apt install python3 python3-venv libxcb-cursor0"
    exit 1
fi
# Own environment: these distributions block pip on the system Python.
[ -x .venv/bin/python ] || python3 -m venv .venv || exit 1
.venv/bin/python -c 'import segno, PySide6, keyring' 2>/dev/null || .venv/bin/pip install -q -e . || exit 1
exec .venv/bin/python launcher.py
