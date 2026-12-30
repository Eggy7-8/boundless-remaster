# Run offscreen against a temporary field party and check both sides of the arch.
$ErrorActionPreference = 'Stop'
$play = 'W2 U1 W1 D1 W1 Q'
$log = & "$PSScriptRoot\test.ps1" $play -At '444,14,22' -Fast -Size 1720x720 -Limit 200 -More '-Set=40A1:7,P501:25','-Hour=12','-Seed=5'
$crossings = @($log | Select-String 'continuous field (\S+), zone (\d+), retained (\d)')
if ($crossings.Count -ne 3) { throw "Expected three stage observations. Got $($crossings.Count)" }
$stage = $crossings[0].Matches[0].Groups[1].Value
for ($i = 0; $i -lt 3; $i++) {
    $match = $crossings[$i].Matches[0].Groups
    if ($match[1].Value -ne $stage -or $match[2].Value -ne @(444,445,444)[$i] -or $match[3].Value -ne @(0,1,1)[$i]) {
        throw "Unexpected terrain reload or crossing at $($crossings[$i])"
    }
}
foreach ($point in '445, at 46,57','444, at 14,22') {
    if (-not ($log -match "script: zone $point, height 2\.00$")) { throw "Missed gate destination $point" }
}
'Ranch gate retained its terrain and both one-step crossings passed.'
