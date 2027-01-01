@echo off
cd /d "%~dp0"
py -m pip install -e ".[build]" || goto end
py -m PyInstaller --noconfirm --clean --onefile --windowed --name TwilightPair --icon twilightpair/assets/icon.ico --add-data "twilightpair/assets;twilightpair/assets" --add-data "twilightpair/web;twilightpair/web" --add-data "twilightpair/repair.ps1;twilightpair" --add-data "twilightpair/reset.ps1;twilightpair" launcher.py || goto end
echo Done: dist\TwilightPair.exe
:end
pause
