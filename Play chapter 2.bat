@echo off
rem Starts at Lentimas Town, with a save of its own (saves\chapter2.sav) and a borrowed team around level 47. Your own game is Play.bat.
rem play\ is a copy for playing, made by convert\playcopy.ps1: work on the game does not disturb it.
set "GAME=%~dp0play\BoundlessRemaster.uproject"
if not exist "%GAME%" set "GAME=%~dp0BoundlessRemaster.uproject"
start "" "%USERPROFILE%\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%GAME%" -Save=chapter2 -game -fullscreen -nosplash -DisablePython -AsyncLoadingThread -AsyncPostLoad
