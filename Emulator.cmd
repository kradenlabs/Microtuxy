@echo off
cd /d "%~dp0"
wsl.exe -d Ubuntu -- bash emu.sh
if errorlevel 1 pause
