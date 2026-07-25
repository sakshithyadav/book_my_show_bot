$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

$env:BMS_URLS = "https://in.bookmyshow.com/movies/hyderabad/spider-man-brand-new-day/buytickets/ET00502689/20260805?etCodes=ET00502689&language=english&refEventCode=ET00502689|https://in.bookmyshow.com/cinemas/HYD/pvr-superplex-inorbit-luxe-pxl-4dx-cyberabad/buytickets/PIIC/20260802|https://in.bookmyshow.com/movies/hyderabad/spider-man-brand-new-day/buytickets/ET00505091/20260731?etCodes=ET00505091&language=english&refEventCode=ET00505091"
$env:THEATER_NAMES = "Allu cinemas|PVR Superplex Inorbit:PXL|Prasad Multiplex"
$env:TARGET_DATES = "20260806|20260803|20260731"
$env:TARGET_TIMES = "8:00 PM|4:00 PM;7:00 PM;10:00 PM|8:05 PM,1:20 PM"
# Fallback single var required by checker.py: also set TARGET_TIME (global fallback)
$env:TARGET_TIME = "8:00 PM|4:00 PM;7:00 PM;10:00 PM|8:05 PM,1:20 PM"
$env:MAX_MESSAGES = "10"
$env:EMAIL_ADDRESS = "sakshithsunny6@gmail.com"
if (-not $env:EMAIL_PASSWORD) {
    $env:EMAIL_PASSWORD = "vtbv fzqc forg inke"
}
$env:EMAIL_TO = "sakshithsunny6@gmail.com"

$pythonExe = Join-Path $scriptDir "venv\Scripts\python.exe"
if (-not (Test-Path $pythonExe)) {
    $pythonExe = "python"
}

& $pythonExe .\checker.py
