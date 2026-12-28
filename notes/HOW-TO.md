# How to build, run and test

Paths: engine `C:\Users\blake\Epic Games\UE_5.9`, this project `C:\Users\blake\Documents\Boundless Remaster`. The ROM is only read, from
`Boundless Deluxe\roms\`. Needs Python with Pillow, and Visual Studio 2022 with C++ and the .NET Framework 4.8 SDK.

1. ROM to files (2 seconds, writes `extracted/`):
   `python -X utf8 convert\aspertia.py "C:\Users\blake\Documents\Boundless Deluxe\roms\Boundless Black 2 v1.1.0.nds"`
2. Compile the C++ (about 30 seconds): `...\UE_5.9\Engine\Build\BatchFiles\Build.bat BoundlessRemasterEditor Win64 Development "-Project=<project>\BoundlessRemaster.uproject"`
3. Files to Unreal assets (writes `Content/Boundless/`), after step 1 changed models, textures or sprites:
   `...\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe "<project>\BoundlessRemaster.uproject" -run=pythonscript "-script=<project>/convert/unreal_import.py" -unattended -nosplash -AllowCommandletRendering`
   (without a renderer it can't build materials; the first time ever it builds the engine's shaders for some minutes).
4. Test without a window: `convert\test.ps1 "rD5 S:street F Q" -Size 3440x1440`. The words press the controller's buttons:
   U D L R + tiles walk, r before it runs, A confirm, B cancel, M menu, W2 waits, S:name saves `pictures\name.png`, F logs the frame rate, Q quits.
   `-At zone,x,z` starts elsewhere (427 the city, 435 the Center). The log line after a walk says where it ended.

Run PowerShell, not Git Bash, for the engine's .bat files: the space in "Epic Games" breaks them there.
