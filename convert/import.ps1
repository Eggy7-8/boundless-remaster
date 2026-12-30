# extracted/ -> Unreal assets, without a window. Models that did not change are left as they are.
param([switch]$Maps)     # -Maps: only the Town Map and the world's
$root = Split-Path $PSScriptRoot; $log = "$root\Saved\Logs\import.log"; $t = Get-Date
if (-not $Maps) { python "$PSScriptRoot\field_art.py" }
if (-not $Maps -and $LASTEXITCODE) { throw "Field texture conversion failed" }
& "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\BoundlessRemaster.uproject" -run=pythonscript "-script=$($root -replace '\\', '/')/convert/$(if ($Maps) { 'map_import' } else { 'unreal_import' }).py" -unattended -nosplash -AllowCommandletRendering -Multiprocess "-abslog=$log" | Out-Null
"exit $LASTEXITCODE after $([int]((Get-Date) - $t).TotalSeconds) seconds"
Select-String -CaseSensitive -Path $log -Pattern 'REMASTER|LogPython: Error|Traceback' | ForEach-Object { $_.Line }
