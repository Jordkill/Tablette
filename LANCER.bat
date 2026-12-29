@echo off
cd /d "%~dp0"
py -m pip install psutil
py serveur.py
pause
