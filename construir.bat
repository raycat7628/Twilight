@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt -r requirements-build.txt || goto fin
py -m PyInstaller --noconfirm --clean --onefile --windowed --name Twilight --icon beamqr/recursos/icono.ico --add-data "beamqr/recursos;beamqr/recursos" --add-data "beamqr/web;beamqr/web" --add-data "beamqr/reparar.ps1;beamqr" lanzador.py || goto fin
if not exist entrega mkdir entrega
copy /y dist\Twilight.exe entrega\ >nul || goto fin
copy /y LEEME.txt entrega\ >nul || goto fin
powershell -NoProfile -Command "Compress-Archive -Force -Path 'entrega\*' -DestinationPath 'Twilight-para-compartir.zip'" || goto fin
echo Listo: Twilight-para-compartir.zip
:fin
pause
