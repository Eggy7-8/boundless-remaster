# Exercise the real move picker with synthetic button presses and an isolated party.
$ErrorActionPreference = 'Stop'
$play = 'M P:Wild T InspectLesson Lesson:85 W0.6 A W0.6 A W0.6 A W0.6 A InspectLesson W0.6 A W0.6 D A W1 InspectLesson Q'
$log = & "$PSScriptRoot\test.ps1" $play -At '427,15,58' -Size 960x540 -Fast -More '-Set=40A1:7,P501:25,M33:0','-Seed=5' -Limit 160
$states = @($log | Select-String 'lesson test:')
$states | ForEach-Object { $_.Line }
if ($states.Count -ne 3 -or
    $states[0].Line -notmatch 'first move 33, pending 0, confirming 0' -or
    $states[1].Line -notmatch 'first move 33, pending 85, confirming 0' -or
    $states[2].Line -notmatch 'first move 85, pending 0, confirming 0') {
    $log | Select-Object -Last 14
    throw 'Unexpected move after repeated confirmation or deliberate replacement'
}
'Move replacement check passed'
