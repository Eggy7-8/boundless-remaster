@echo off
rem Starts the game full screen at the monitor's own size. Options (or Escape) opens the menu with "Quit to desktop".
rem play\ is a copy for playing, made by convert\playcopy.ps1: work on the game does not disturb it.
set "GAME=%~dp0play\BoundlessRemaster.uproject"
if not exist "%GAME%" set "GAME=%~dp0BoundlessRemaster.uproject"
start "" "%USERPROFILE%\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%GAME%" -game -fullscreen -nosplash -DisablePython -AsyncLoadingThread -AsyncPostLoad
