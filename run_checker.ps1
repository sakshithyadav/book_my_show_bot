$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptDir

$env:BMS_URL = "https://in.bookmyshow.com/movies/hyderabad/the-odyssey/buytickets/ET00504055/20260727"
$env:THEATER_NAME = "Allu cinemas"
$env:TARGET_DATE = "20260727"
$env:TARGET_TIME = "7:45 PM"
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
