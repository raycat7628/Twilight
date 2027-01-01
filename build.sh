#!/usr/bin/env bash
# Builds dist/TwilightPair and adds it to the applications menu.
set -e
cd "$(dirname "$(readlink -f "$0")")"
python3 -m venv .venv-build
.venv-build/bin/pip install -q -e ".[build]"
.venv-build/bin/python -m PyInstaller --noconfirm --clean --onefile --name TwilightPair \
    --add-data twilightpair/assets:twilightpair/assets --add-data twilightpair/web:twilightpair/web \
    --add-data twilightpair/system.sh:twilightpair launcher.py
mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/icons
install -m 755 dist/TwilightPair ~/.local/bin/TwilightPair
cp twilightpair/assets/logo.png ~/.local/share/icons/twilightpair.png
cat > ~/.local/share/applications/twilightpair.desktop <<END
[Desktop Entry]
Type=Application
Name=TwilightPair
Exec="$HOME/.local/bin/TwilightPair"
Icon=$HOME/.local/share/icons/twilightpair.png
Categories=Network;Game;
END
echo "Done: TwilightPair is in the applications menu."
