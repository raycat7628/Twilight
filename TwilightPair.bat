@echo off
cd /d "%~dp0"
py -m pip install -q -e . && py -m twilightpair
pause
