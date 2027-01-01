#!/usr/bin/env bash
# Equivalente de Twilight.bat para Arch y Debian. La primera vez necesita internet.
cd "$(dirname "$(readlink -f "$0")")" || exit 1

if ! python3 -c 'import ensurepip' 2>/dev/null; then
    echo "Faltan paquetes de Python. Instálalos y vuelve a ejecutar ./twilight.sh"
    echo "  Arch:   sudo pacman -S python"
    echo "  Debian: sudo apt install python3 python3-venv libxcb-cursor0"
    exit 1
fi
# Entorno propio: Arch y Debian no dejan usar pip sobre el Python del sistema.
[ -x .venv/bin/python ] || python3 -m venv .venv || exit 1
.venv/bin/python -c 'import segno, PySide6' 2>/dev/null || .venv/bin/pip install -q -r requirements.txt || exit 1

if [ "${1:-}" = --acceso-directo ]; then
    mkdir -p ~/.local/share/applications
    cat > ~/.local/share/applications/twilight.desktop <<FIN
[Desktop Entry]
Type=Application
Name=Twilight
Exec="$PWD/twilight.sh"
Icon=$PWD/beamqr/recursos/logo.png
Categories=Network;Game;
FIN
    echo "Twilight añadido al menú de aplicaciones."
    exit
fi
exec .venv/bin/python lanzador.py
