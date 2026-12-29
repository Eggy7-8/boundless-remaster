# extracted/ -> Unreal assets, without a window. Models that did not change are left as they are.
$root = Split-Path $PSScriptRoot; $log = "$root\Saved\Logs\import.log"; $t = Get-Date
& "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$root\BoundlessRemaster.uproject" -run=pythonscript "-script=$($root -replace '\\', '/')/convert/unreal_import.py" -unattended -nosplash -AllowCommandletRendering -Multiprocess "-abslog=$log" | Out-Null
"exit $LASTEXITCODE after $([int]((Get-Date) - $t).TotalSeconds) seconds"
Select-String -CaseSensitive -Path $log -Pattern 'REMASTER|LogPython: Error|Traceback' | ForEach-Object { $_.Line }
