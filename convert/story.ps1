# Plays the story by itself, from "New game" to the ship at Virbank, one piece after the other from saves\story.sav (never the player's save), and says where it got stuck. About 20 minutes.
#   .\convert\story.ps1            all of it          .\convert\story.ps1 -From 5       from that piece, with what the last run saved before it
param([int]$From = 1)
$root = Split-Path $PSScriptRoot; $save = "$root\saves\story.sav"
$strong = '+:P59:70'   # a gift to the front of the party that wins every battle; "+:" alone makes everyone well
$pieces = @(    # what it should reach, and the way there
    @(427, "rN:z427 W1 rN:9,57 W1 G rN:4,10 W1 G rN:p2 A W1 G rN:5,16 W1 G rN:p2 A W1 G W1 Y W1 G W1 Y W1 G $strong"),
    @(446, '+: rN:5,12 W1 G W1 G rN:z435 W1 G W2 G rN:z427 W1 G rN:20,7 W1 G rN:z438 W1 G rN:3,11 W1 G rN:z437 W1 G rN:21,27 W1 G W1 Y rN:59,22 W1 G rN:z439 W1 G rN:12,55 W1 G rN:17,30 W1 G rN:16,29 W1 G +: rN:z446 W1 G rN:30,5 W1 G'),
    @(439, '+: rN:z444 W1 G rN:z445 W1 G rN:41,45 W1 G rN:22,33 W1 G rN:23,12 W1 G rN:43,13 W1 G rN:51,24 W1 G +: rN:z444 rN:z446 rN:z439 W1 G rN:17,27 W1 G'),
    @(489, '+: rN:z440 W1 G rN:z439 W1 G +: rN:z437 W1 G rN:z438 rN:z427 W1 G rN:z436 W1 G +: rN:z489 W1 G'),
    @(447, '+: rN:p1 A W1 G rN:p2 A W1 G +: rN:p0 A W1 G W1 G rN:z436 rN:z427 W1 G rN:z438 rN:z437 W1 G +: rN:z439 rN:26,21 W1 C1 W1 G rN:z446 W1 G +: rN:31,6 W1 G rN:33,20 W1 G +: rN:z447 W1 G'),
    @(457, '+: rN:z448 W1 G rN:14,11 W1 G rN:z456 rN:z457 W1 G rN:p3 A W1 G'),
    @(457, '+:P68:70 rN:p5 A W1 G rN:p6 A W1 G'),
    @(457, '+: rN:p7 A W1 G rN:p4 A W1 G rN:p3 A W1 G'),
    @(448, '+: rN:z456 rN:z448 W1 G rN:z455 W1 G rN:9,3 W1 G rN:p1 A W1 G +: rN:z502 W1 G rN:p1 A W1 G rN:p2 A W1 G +: rN:p0 A W1 G W1 G rN:z455 W1 G rN:z448 W1 G rN:47,30 W1 G'),
    @(452, "+: rN:p9 A W1 G $strong rN:z447 rN:z446 W1 G rN:p22 A W1 G +: rN:z447 rN:z448 W1 G rN:47,30 W1 G rN:z452 W1 G rN:p3 A W1 G")
)
for ($i = $From; $i -le $pieces.Count; $i++)
{
    foreach ($old in $save, "$save.bak") { if (Test-Path $old) { Remove-Item $old } }; if ($i -gt 1) { Copy-Item "$root\saves\story$($i - 1).sav" $save }
    $begin = if ($i -gt 1) { 'W3 A W2 P:Continue W4' } else { 'W3 A W2 P:New W3 Y W3 G' }
    $said = & "$PSScriptRoot\test.ps1" "$begin $($pieces[$i - 1][1]) W1 M W0.5 P:Save W1 P:Yes W3 Q" -Size 640x360 -Fast -Limit 280 -More '-Save=story', '-Hour=12', '-Seed=7'
    $end = ($said | Select-String 'saved: zone (\d+)' | Select-Object -Last 1); $wrong = $said | Select-String 'no way from|Fatal|stopped: took|battle over: lost'
    if ($wrong -or -not $end -or [int]$end.Matches[0].Groups[1].Value -ne $pieces[$i - 1][0]) { "piece ${i}: WRONG, should end in zone $($pieces[$i - 1][0])"; $wrong; $said | Select-Object -Last 15; exit 1 }
    Copy-Item $save "$root\saves\story$i.sav" -Force; "piece ${i}: right, $($end.Line -replace '.*saved: ')"
}
'story check: 0 wrong'
