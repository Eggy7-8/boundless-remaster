# Several test runs at once, then one sheet of small pictures: .\convert\pictures.ps1 'start|427,15,58|S:start' 'house|428,5,9|S:house'
$here = $PSScriptRoot; $root = Split-Path $here
$jobs = foreach ($a in $args) { $n, $at, $play = $a.Split('|'); Start-Job { param($s, $n, $at, $play) "== $n"; & "$s\test.ps1" "W3 $play Q" -At $at | Where-Object { $_ -notmatch 'GameInput' } } -ArgumentList $here, $n, $at, $play; Start-Sleep 5; while (@(Get-Job -State Running).Count -ge 3) { Start-Sleep 1 } }   # three at once: more run out of video memory
$jobs | Wait-Job | Receive-Job
$names = ($args | ForEach-Object { [regex]::Matches($_, 'S:(\w+)') } | ForEach-Object { $_.Groups[1].Value }) -join ' '
python -c "import sys; from PIL import Image; n = sys.argv[2:]; o = Image.new('RGB', (3440, 720*((len(n) + 1)//2))); [o.paste(Image.open(f'{sys.argv[1]}/pictures/{k}.png').convert('RGB').resize((1720, 720)), (i % 2*1720, i//2*720)) for i, k in enumerate(n)]; o.save(sys.argv[1] + '/pictures/_sheet.jpg', quality=88)" $root $names.Split(' ')
