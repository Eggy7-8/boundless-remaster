# Plays the game without a window and prints what it logged. Example:
#   .\convert\test.ps1 "S:start D3 F Q" -Size 3440x1440 -At 427,15,58
param([string]$Play, [string]$Size = '3440x1440', [string]$At = '', [string[]]$More = @(), [switch]$Pad, [switch]$Fast, [switch]$Sound, [int]$Limit = 100, [switch]$MeasureMemory)   # -Pad: takes the real controllers too; -Fast: a 20th of a second of game per picture, however quickly those come
$root = Split-Path $PSScriptRoot; $w, $h = $Size.Split('x'); $log = "$root\Saved\Logs\test-$PID.log"
$a = @("$root\BoundlessRemaster.uproject", '-game', '-RenderOffscreen', '-windowed', "-ResX=$w", "-ResY=$h", '-ForceRes', '-nosplash', '-DisablePython', '-AsyncLoadingThread', '-AsyncPostLoad', '-novsync', '-Multiprocess', "-Play=$Play", "-abslog=$log")
if (-not $Pad) { $a += '-unattended' }
if (-not $Sound) { $a += '-nosound' }      # -Sound: with the real audio engine; nothing is heard, as the game is not the window in front
if ($Fast) { $a += '-benchmark', '-fps=20' }
if ($At) { $a += "-At=$At" }
$quoted = ($a + $More | ForEach-Object { if ($_ -match ' ') { if ($_ -match '^(-\w+=)(.*)$') { $Matches[1] + '"' + $Matches[2] + '"' } else { '"' + $_ + '"' } } else { $_ } }) -join ' '
$p = Start-Process "$env:USERPROFILE\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" $quoted -PassThru -WindowStyle Hidden
if ($MeasureMemory) {
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $peak = 0L
    while (-not $p.WaitForExit(250)) {
        $p.Refresh()
        try { $peak = [math]::Max($peak, $p.PeakWorkingSet64) } catch [InvalidOperationException] { break }
        if ($clock.Elapsed.TotalSeconds -ge $Limit) { $p.Kill(); "stopped: took over $Limit seconds"; break }
    }
    'Peak working set: {0:F1} MiB' -f ($peak / 1MB)
} elseif (-not $p.WaitForExit($Limit * 1000)) { $p.Kill(); "stopped: took over $Limit seconds" }
Select-String -Path $log -Pattern 'LogRemaster|LogStory|LogBattle|LogGameInput|LogInput|Fatal|Assertion|Ensure' | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[ \d]*\]', '' }
