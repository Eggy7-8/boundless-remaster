@echo off
rem Starts the game full screen at the monitor's own size. Options (or Escape) opens the menu with "Quit to desktop".
start "" "%USERPROFILE%\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0BoundlessRemaster.uproject" -game -fullscreen -nosplash -DisablePython -AsyncLoadingThread -AsyncPostLoad
