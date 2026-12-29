# Measures normal-clock, offscreen field transitions.
param(
    [string]$Size = '3440x1440',
    [ValidateSet('All','Park','Districts','Seams')][string]$Only = 'All',
    [ValidateRange(1,1000)][double]$LimitMs = 50,
    [ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Label = 'hitch',
    [ValidateRange(1,120)][int]$TimeoutSeconds = 60,
    [switch]$Trace
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$output = Join-Path $root 'Saved\HitchCheck'
New-Item -ItemType Directory -Path $output -Force | Out-Null
$cases = @(
    @{
        Name = 'Park'; At = '62,51,44'; Windows = 'park'
        Play = 'W2 F:ready N:z64 W2 F:park Q'; Events = 'zone timing 64:'
    }
    @{
        Name = 'Districts'; At = '427,16,36'; Windows = 'castelia','route4','driftveil'
        Play = 'W2 F:ready Z:28,60,13 W2 F:castelia Z:326,45,107 W2 F:route4 Z:96,18,46 W2 F:driftveil Q'
        Events = 'zone timing 28:', 'zone timing 326:', 'zone timing 96:'
    }
    @{
        Name = 'Seams'; At = '437,63,22'; Windows = 'east','west'
        Play = 'W2 F:ready N:z439 W2 F:east N:z437 W2 F:west Q'
        Events = 'walked into zone 439', 'walked into zone 437'
    }
)
$test = Join-Path $PSScriptRoot 'test.ps1'
$memory = @{}
if ((Get-Command $test).Parameters.ContainsKey('MeasureMemory')) { $memory.MeasureMemory = $true }
$bad = $false
foreach ($case in $cases) {
    if ($Only -ne 'All' -and $Only -ne $case.Name) { continue }
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        $free = (Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
        if ($free -gt 6291456) { break }
        Start-Sleep -Seconds 3
    }
    if ($free -le 6291456) { throw "Only $free KiB free before $($case.Name)" }
    $stem = Join-Path $output "$Label-$($case.Name)"
    $more = @('-ProfileField','-Set=40A1:7,40B1:3','-Seed=5','-Hour=12')
    if ($Trace) { $more += '-trace=cpu,frame,bookmark,loadtime,file,gpu', "-tracefile=$stem.utrace" }
    $lines = & $test $case.Play -At $case.At -Size $Size -Sound -Limit $TimeoutSeconds -More $more @memory
    $lines | Set-Content -LiteralPath "$stem.log" -Encoding UTF8
    $lines -match '^Peak working set:' | ForEach-Object { "$($case.Name) $_" }
    if ($lines -match 'Fatal error|Assertion failed|stopped: took over|script: no way') {
        Write-Warning "$($case.Name) did not finish. See $stem.log"
        $bad = $true
    }
    $ready = $lines | Select-String -SimpleMatch 'frame times ready:' | Select-Object -First 1
    $eventLines = if ($ready) { $lines | Select-Object -Skip $ready.LineNumber } else { @() }
    foreach ($event in $case.Events) {
        if (-not ($eventLines -match $event)) {
            Write-Warning "$($case.Name) did not reach '$event'. See $stem.log"
            $bad = $true
        }
    }
    foreach ($window in $case.Windows) {
        $match = $lines | Select-String -Pattern ("frame times " + [regex]::Escape($window) + ":.*slowest ([\d.]+) ms") | Select-Object -Last 1
        if (-not $match) {
            Write-Warning "Missing $($case.Name) / $window in $stem.log"
            $bad = $true
            continue
        }
        $ms = [double]::Parse($match.Matches[0].Groups[1].Value, [cultureinfo]::InvariantCulture)
        $state = if ($ms -gt $LimitMs) { $bad = $true; 'OVER' } else { 'OK' }
        '{0,-10} {1,-10} {2,8:F2} ms  {3}' -f $case.Name, $window, $ms, $state
    }
}
if ($bad) { exit 1 }
