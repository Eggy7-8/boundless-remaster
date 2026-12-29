# Captures an offscreen field and battle benchmark plus an Unreal Insights trace at each size.
param([ValidatePattern('^[a-zA-Z0-9_-]+$')][string]$Label='profile')
$ErrorActionPreference='Stop'
$output=Join-Path (Split-Path $PSScriptRoot) 'Saved\FieldProfile'
New-Item -ItemType Directory -Path $output -Force | Out-Null
$play='F:warmup W3 F:427 Z:445,32,33 W3 F:445 Z:446,33,31 W3 F:446 Z:448,32,14 W3 F:448 Z:427,16,36 W2 F:prep M P:Wild T W3 F:battle Q'
foreach ($size in '1920x1080','3440x1440') {
    $free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
    if ($free -le 6291456) { throw "Only $free KiB free before the $size profile" }
    $trace=Join-Path $output "$Label-$size.utrace"
    $log=Join-Path $output "$Label-$size.log"
    & "$PSScriptRoot/test.ps1" $play -Size $size -At '427,16,36' -Sound -More @('-ProfileField','-Set=40A1:7,P498:20','-Hour=12','-Seed=5','-trace=cpu,frame,bookmark,loadtime,file,gpu',"-tracefile=$trace") | Tee-Object -FilePath $log
    foreach ($scene in '427','445','446','448','battle') {
        if (-not (Select-String -LiteralPath $log -SimpleMatch "frame times $($scene):" -Quiet)) {
            throw "Missing $scene measurements at $size"
        }
    }
}
