#!/usr/bin/env bash
# Equivalente de construir.bat: crea dist/Twilight (un solo archivo) y lo añade al menú.
set -e
cd "$(dirname "$(readlink -f "$0")")"

python3 -m venv .venv-build
.venv-build/bin/pip install -q -r requirements.txt -r requirements-build.txt
.venv-build/bin/python -m PyInstaller --noconfirm --clean --onefile --name Twilight \
    --add-data beamqr/recursos:beamqr/recursos --add-data beamqr/web:beamqr/web \
    --add-data beamqr/sistema.sh:beamqr lanzador.py

mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/icons
install -m 755 dist/Twilight ~/.local/bin/Twilight
cp beamqr/recursos/logo.png ~/.local/share/icons/twilight.png
cat > ~/.local/share/applications/twilight.desktop <<FIN
[Desktop Entry]
Type=Application
Name=Twilight
Exec="$HOME/.local/bin/Twilight"
Icon=$HOME/.local/share/icons/twilight.png
Categories=Network;Game;
FIN
echo "Listo: Twilight está en el menú de aplicaciones y en dist/Twilight"
