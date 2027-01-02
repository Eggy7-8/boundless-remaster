# The player's own copy of the built game, in play\, so that work on the game never stops or changes what is being played. Play.bat starts it.
#   .\convert\playcopy.ps1      after a finished and checked change; not while it is being played
# Saves and options are the real ones (links).
$root = Split-Path $PSScriptRoot; $to = "$root\play"
if (Get-CimInstance Win32_Process -Filter "name='UnrealEditor.exe'" | Where-Object CommandLine -match '\\play\\BoundlessRemaster') { 'the game is being played: close it first'; exit 1 }
if (Test-Path "$root\Binaries\Win64\UnrealEditor-Remaster.dll") { New-Item -ItemType Directory -Force $to, "$to\Saved", "$to\convert" | Out-Null } else { 'no built game'; exit 1 }
foreach ($d in 'Content', 'extracted', 'Binaries', 'Config') { robocopy "$root\$d" "$to\$d" /MIR /MT:16 /NFL /NDL /NJH /NJS /NP /XD "$root\extracted\trailer" /XF '*.pdb' | Out-Null; if ($LASTEXITCODE -ge 8) { "$d was not copied"; exit 1 } }
Copy-Item "$root\BoundlessRemaster.uproject" $to -Force; Copy-Item "$root\convert\white2_wild.json" "$to\convert" -Force
foreach ($l in 'saves', 'Saved\Config') { if (-not (Test-Path "$to\$l")) { New-Item -ItemType Junction -Path "$to\$l" -Target "$root\$l" | Out-Null } }
'ready to play'; exit 0
