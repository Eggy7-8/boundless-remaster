# Runs the scripted controller paths without a visible window.
param([ValidateSet('all','opening','city','center')][string]$Only='all')
$ErrorActionPreference='Stop'
function Check-Controller($Name, $Buttons, $At, $More, $Checkpoints) {
    if ($Only -ne 'all' -and $Only -ne $Name) { return }
    $free=(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory
    if ($free -le 6291456) { throw "Only $free KiB free before controller test $Name" }
    $testLog = & "$PSScriptRoot/test.ps1" $Buttons -Size 960x540 -At $At -Fast -More $More
    $testLog
    if ($Name -eq 'center' -and -not ($testLog -match 'LogRemasterShop.+bought')) {
        throw 'Controller checkout did not complete a purchase'
    }
    $passed = @($testLog | Where-Object { $_ -match 'controller checkpoint .+ passed' })
    if ($passed.Count -ne $Checkpoints -or $testLog -match 'controller checkpoint .+ failed') {
        throw "Controller test $Name passed $($passed.Count) of $Checkpoints checkpoints"
    }
}
$slot = '-Save=controller-check-' + [guid]::NewGuid().ToString('N')
$fixture = '-Set=40A1:7,P498:50,I4:5,I442:1,F746:1,F614:1'
Check-Controller 'opening' 'E:Title A E:TitleMenu A J:Keyboard U A M A E:NameEntered J:Opened Q' '' @($slot) 5
Check-Controller 'city' 'M E:Pause R A E:Bag L A A E:Map R B E:Bag B E:Pause L L A E:Dex A E:DexPage B E:Dex B E:Pause B M R D A E:Options R B E:Pause B M D A J:Battle W1 A E:Moves W1 B W1 D A E:BattleBag W1 B E:Battle W1 R A J:Free Q' '427,16,36' @($slot,$fixture,'-Seed=5') 16
Check-Controller 'center' 'U A J:Boxes R K:Gamepad_RightShoulder JB:Free Z:435,9,16 R1 A J:ShopList W0.7 A E:ShopCount A U A W0.6 B W1.5 E:ShopCounter JB:Free Q' '435,4,12' @($slot,$fixture) 6
