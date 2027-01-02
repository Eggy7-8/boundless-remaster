# extracted/ -> Unreal assets, without a window. Models that did not change are left as they are.
param([switch]$Maps, [switch]$Badges, [switch]$Title)     # -Maps: only the Town Map and the world's; -Badges: only the badges' models; -Title: only the title screen's light
$one = if ($Maps) { 'map_import' } elseif ($Badges) { 'badge_import' } elseif ($Title) { 'title_import' }
$root = Split-Path $PSScriptRoot; $log = "$root\Saved\Logs\import.log"; $t = Get-Date
if (-not $one) { python "$PSScriptRoot\field_art.py" }
if (-not $one -and $LASTEXITCODE) { throw "Field texture conversion failed" }
& "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\BoundlessRemaster.uproject" -run=pythonscript "-script=$($root -replace '\\', '/')/convert/$(if ($one) { $one } else { 'unreal_import' }).py" -unattended -nosplash -AllowCommandletRendering -Multiprocess "-abslog=$log" | Out-Null
"exit $LASTEXITCODE after $([int]((Get-Date) - $t).TotalSeconds) seconds"
Select-String -CaseSensitive -Path $log -Pattern 'REMASTER|LogPython: Error|Traceback' | ForEach-Object { $_.Line }
if (-not $one) { python -X utf8 "$PSScriptRoot\sky_hd.py" }     # the whole run put the old sky and ground pictures back
