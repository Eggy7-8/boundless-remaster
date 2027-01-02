# Plays the story by itself, from "New game" to the sixth badge, the plane to Lentimas Town and on to Lacunosa Town, and says where it got stuck. Saves are its own (saves\story*.sav), never the player's.
#   .\convert\story.ps1            three pieces side by side, each from the save the last good run left before it (about 6 minutes)
#   .\convert\story.ps1 -InOrder   one unbroken run, needed when a piece or the start of the story has changed (about 20)     -From 5: from that piece on
param([int]$From = 1, [int]$Only = 0, [switch]$InOrder)
$root = Split-Path $PSScriptRoot
$strong = '+:P59:70'   # a gift to the front of the party that wins every battle; "+:" alone makes everyone well
$pieces = @(    # what it should reach, and the way there
    @(427, "rN:z427 W1 rN:9,57 W1 G rN:4,10 W1 G rN:p2 A W1 G rN:5,16 W1 G rN:p2 A W1 G W1 Y W1 G W1 Y W1 G $strong"),
    @(446, '+: rN:5,12 W1 G W1 G rN:z435 W1 G W2 G rN:z427 W1 G rN:20,7 W1 G rN:z438 W1 G rN:3,11 W1 G rN:z437 W1 G rN:21,27 W1 G W1 Y rN:59,22 W1 G rN:z439 W1 G rN:12,55 W1 G rN:17,30 W1 G rN:16,29 W1 G +: rN:z446 W1 G rN:30,5 W1 G'),
    @(439, '+: rN:z444 W1 G rN:z445 W1 G rN:41,45 W1 G rN:22,33 W1 G rN:23,12 W1 G rN:43,13 W1 G rN:51,24 W1 G +: rN:z444 rN:z446 rN:z439 W1 G rN:17,27 W1 G'),
    @(489, '+: rN:z440 W1 G rN:z439 W1 G +: rN:z437 W1 G rN:z438 rN:z427 W1 G rN:z436 W1 G +: rN:z489 W1 G'),
    @(447, '+:P68:70 rN:p1 A W1 G rN:p2 A W1 G +: rN:p0 A W1 G W1 G rN:z436 rN:z427 W1 G rN:z438 rN:z437 W1 G +: rN:z439 rN:26,21 W1 C1 W1 G rN:z446 W1 G +: rN:31,6 W1 G rN:33,20 W1 G +: rN:z447 W1 G'),
    @(457, '+: rN:z448 W1 G rN:14,11 W1 G rN:z456 rN:z457 W1 G rN:p3 A W1 G'),
    @(457, '+:P68:70 rN:p5 A W1 G +: rN:p6 A W1 G'),
    @(457, '+: rN:p7 A W1 G rN:p4 A W1 G rN:p3 A W1 G'),
    @(448, '+: rN:z456 rN:z448 W1 G rN:z455 W1 G rN:9,3 W1 G rN:p1 A W1 G +: rN:z502 W1 G rN:p1 A W1 G rN:p2 A W1 G +: rN:p0 A W1 G W1 G rN:z455 W1 G rN:z448 W1 G rN:47,30 W1 G'),
    @(448, "+: rN:p9 A W1 G $strong rN:z447 rN:z446 W1 G rN:p22 A W1 G +: rN:z447 rN:z448 W1 G rN:47,30 W1 G"),
    @(38, '+: rN:z452 W1 G rN:p3 A W1 G W1 G'),
    @(40, '+: rN:z28 W1 G rN:z31 W1 G rN:p0 A W1 G rN:z28 W1 G rN:z40 W1 G'),
    @(495, '+: rN:z495 W1 G rN:50,9 W1 G'),
    @(488, '+: rN:z40 W1 G rN:z28 W1 G rN:z31 W1 G rN:z29 W1 G rN:16,13 U1 W6 G rN:68,5 U1 W6 G rN:104,17 W1 G +: rN:105,17 U1 W6 G rN:29,4 rN:28,4 L1 W6 G rN:82,14 W1 G rN:82,14 R1 W6 G'),
    @(30, '+:P430:80 rN:15,11 U1 A W1 G +: rN:9,12 D1 W6 G rN:z31 W1 G rN:z30 W1 G rN:12,7 W1 G'),
    @(490, '+:P59:70 rN:z32 W1 G rN:z51 W1 G rN:z326 W1 G rN:45,104 W1 G +: rN:z490 W1 G'),
    @(64, '+: rN:12,73 W1 G rN:z62 W1 G rN:49,18 W1 G rN:z64 W1 G'),
    @(64, '+: rN:z585 W1 N:14,40 U1 U1 W9 N:29,34 U1 W1 G N:22,40 U1 U1 W9 N:14,16 L1 W1 G N:16,16 U1 U1 W1 G W1 G +: N:16,16 U1 U1 W12 N:45,41 R1 W1 G N:49,41 U1 U1 W1 G W1 G +: N:49,41 U1 U1 W12 N:26,9 L1 W1 G N:28,6 U1 A W1 G N:22,9 U1 U1 W9 rN:z64 W1 G'),
    @(63, '+: rN:71,12 U1 W1 G +: rN:z63 W1 G rN:15,54 W1 G +: rN:15,39 W1 G +: rN:15,24 W1 G +:P445:90,M337:0 rN:15,6 U1 A W1 G +: rN:15,35 W1 G'),
    @(62, '+: rN:z64 W1 G rN:z62 W1 G rN:25,21 W1 G +: rN:p0 A W1 G W1 G'),
    @(253, '+: rN:z91 W1 G rN:z329 W1 G rN:52,21 W1 G rN:15,27 W1 G +:P430:80 +:P59:70 rN:p8 A W1 G +: rN:z253 W1 G'),
    @(104, '+: rN:z96 W1 G rN:61,47 W1 G +: rN:34,14 W1 G rN:p4 A W1 G W2 G'),
    @(97, '+: rN:z96 W1 G rN:z98 W1 G rN:8,4 U1 A W1 G rN:6,61 U1 W4 G W1 rN:7,51 W1 G rN:8,51 R1 W4 G W1 rN:16,51 W1 G rN:16,52 D1 W4 G W1 rN:17,62 W1 G rN:18,62 R1 W4 G W1 G'),
    @(98, '+: rN:26,62 W1 G rN:26,61 U1 W4 G W1 rN:26,39 U1 W4 G W1 rN:26,28 U1 W4 G W1 rN:28,18 R1 W4 G W1 rN:36,19 D1 W4 G W1 rN:38,40 R1 W4 G W1 rN:46,39 U1 W4 G W1 +:P430:80 rN:46,18 U1 A W1 G W2 G W2 G'),
    @(192, '+:P59:70 rN:z96 W1 G rN:z106 W1 G rN:z191 W1 G rN:32,22 W1 G W1 G +: rN:p0 A W1 C0 C0 W1 G W2 G W2 G'),
    @(552, '+: rN:z191 W1 G rN:37,24 W1 G rN:z552 W1 G'),
    @(552, '+: rN:p1 A W1 G'),
    @(191, '+: rN:p0 A W1 G W2 G'),
    @(194, '+:P430:80 rN:z106 W1 G rN:z96 W1 G rN:z331 W1 G rN:43,21 W1 G rN:42,21 W1 G W1 G +: rN:z331 W1 G rN:8,13 W1 G rN:6,13 W1 G W1 G +: rN:z194 W1 G'),
    @(196, '+:P430:80 rN:z195 W1 G rN:9,50 W1 G +: rN:16,39 L1 W2 G rN:8,26 R1 W2 G rN:25,16 L1 W2 G rN:24,16 D1 W2 G +: rN:47,42 W1 G W1 G rN:60,41 D1 W2 G rN:z196 W1 G'),
    @(107, '+: rN:46,14 L1 W2 G rN:43,13 U1 W2 G +: rN:z195 W1 G rN:z107 W1 G rN:38,45 W1 G W1 G'),
    @(338, '+: rN:z337 W1 G rN:40,20 W1 G +: rN:z338 W1 G rN:p0 A W1 G W1 G'),
    @(342, '+: rN:z339 W1 G +: rN:z340 W1 G +: rN:z341 W1 G +: rN:z342 W1 G rN:16,11 U1 A W1 G W4 G'),
    @(108, '+:P430:80 rN:z341 W1 G rN:z340 W1 G rN:z339 W1 G rN:z338 W1 G rN:z337 W1 G +: rN:z107 W1 G rN:z108 W1 G rN:11,48 W1 G W2 G +:'),
    @(107, "$strong rN:13,37 V rN:18,33 V rN:19,24 V rN:15,28 V rN:9,31 V rN:6,36 V rN:3,33 V rN:4,27 V rN:2,21 V rN:10,19 V rN:12,16 V rN:3,12 V rN:15,12 V rN:20,17 V +: rN:p3 A W1 G W2 G rN:11,8 W3 rN:z107 W1 G W2 G"),   # Skyla's Gym: each stretch is run between two blasts (V waits for one), and the wind itself carries one out
    @(458, '+: rN:z111 W1 G rN:p4 A W1 G W3 G W14 G W2 G'),
    @(533, '+:P430:80 rN:z461 W1 G rN:20,8 W1 G rN:19,8 W1 G W2 G +: rN:z531 W1 G rN:z533 W1 G W1 G'),   # Snorlax asleep before Reversal Mountain; then Bianca comes along
    @(412, '+: rN:36,57 W1 G rN:z536 W1 G +: rN:26,25 W1 G rN:z412 W1 G'),
    @(370, '+:P430:80 rN:48,11 W1 G W1 G +: rN:z372 W1 G rN:z370 W1 G'),
    @(406, '+: rN:z406 W1 G'),
    @(406, '+:P430:80 rN:27,11 W1 G W2 G W2 G +: rN:z406 W1 G W1 G +: rN:9,26 W1 G W2 G'),   # the tale of the Giant Chasm, then Hugh at the hero's side against Zinzolin
    @(255, '+: rN:z368 W1 G +: rN:z369 W1 G rN:z255 W1 G rN:60,32 W1 G W1 G'),   # Stonewall on the Village Bridge
    @(120, '+: rN:z366 W1 G rN:z365 W1 G +: rN:z133 W1 G rN:z120 W1 G rN:56,45 W1 G W2 G'),
    @(120, '+:P430:80 rN:z121 W1 G rN:23,52 W1 G W2 G rN:p1 A W1 G W2 G rN:15,28 W1 G rN:15,27 W1 G +: rN:10,20 W1 G rN:p2 A W1 G W2 G rN:5,16 W1 G rN:11,19 W1 G +: rN:16,25 W1 G rN:p5 A W1 G W2 G rN:10,21 W1 G rN:17,24 W1 G +:P445:80 rN:p6 A W1 G W2 G rN:15,22 W1 G rN:17,26 W1 G rN:11,21 W1 G rN:z120 W1 G W2 G'),   # Opelucid's Gym: the left side of both levels; arrows 15,27 north, 10,20 and 16,25 west, and so back. Drayden waits outside
    @(120, '+: rN:34,43 W1 G W1 G +: rN:34,35 W1 G W1 G +: rN:z123 W1 G W14 G W2 G W2 G'),   # Drayden's house, and the city under ice
    @(120, '+:P430:80 rN:p2 A W1 G rN:p3 A W1 G +: rN:p4 A W1 G W2 G +: rN:p1 A W1 G W2 G +: rN:56,45 W1 G W3 G W2 G')   # three Grunts, Zinzolin, the Shadow Triad; chapter 2 ends
)
if ($Only) # one piece, with a save of its own so that several can run side by side
{
    $save = "$root\saves\story-run$Only.sav"; foreach ($old in $save, "$save.bak") { if (Test-Path $old) { Remove-Item $old } }
    if ($Only -gt 1) { Copy-Item "$root\saves\story$($Only - 1).sav" $save }
    $begin = if ($Only -gt 1) { 'W3 A W2 P:Continue W4' } else { 'W3 A W2 P:New W3 Y W3 G' }
    $said = & "$PSScriptRoot\test.ps1" "$begin $($pieces[$Only - 1][1]) W1 M W0.5 P:Save W1 P:Yes W3 Q" -Size 640x360 -Limit 420 -More "-Save=story-run$Only", '-Hour=12', '-Seed=7', '-benchmark', "-fps=$(if ($pieces[$Only - 1][1] -cmatch ' V ') { 60 } else { 20 })"   # as -Fast, but fine steps where the wind leaves no time to lose
    $end = ($said | Select-String 'saved: zone (\d+)' | Select-Object -Last 1); $wrong = $said | Select-String 'no way from|Fatal|stopped: took|battle over: lost'
    if ($wrong -or -not $end -or [int]$end.Matches[0].Groups[1].Value -ne $pieces[$Only - 1][0]) { "piece ${Only}: WRONG, should end in zone $($pieces[$Only - 1][0])"; $wrong; $said | Select-Object -Last 15; exit 1 }
    Copy-Item $save "$root\saves\story$Only.sav" -Force; "piece ${Only}: right, $($end.Line -replace '.*saved: ')"; exit 0
}
$left = [Collections.Queue]@($From..$pieces.Count); $jobs = @(); $said = @()
if ($InOrder) { while ($left.Count) { $said += (& $PSCommandPath -Only $left.Dequeue()) | ForEach-Object { Write-Host $_; $_ }; if ("$said" -match 'WRONG') { break } } }
else
{
    while ($left.Count -or $jobs.Count)
    {
        while ($left.Count -and $jobs.Count -lt 3) { $n = $left.Dequeue(); $jobs += Start-Job { param($f, $n) & $f -Only $n } -ArgumentList $PSCommandPath, $n }
        $done = Wait-Job $jobs -Any; $out = Receive-Job $done; $out | ForEach-Object { Write-Host $_ }; $said += $out; Remove-Job $done; $jobs = @($jobs | Where-Object Id -ne $done.Id)
    }
}
$bad = @($said | Select-String 'WRONG').Count; "story check: $bad wrong"; exit $bad
