$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Venv = Join-Path $Backend ".venv"
$ApiHost = "127.0.0.1"
$ApiPort = "8000"
$UiHost = "127.0.0.1"
$UiPort = "5173"

function Get-Python {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        return @("py", "-3")
    }
    if (Get-Command python -ErrorAction SilentlyContinue) {
        return @("python")
    }
    throw "Python 3 is required."
}

if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js and npm are required."
}

$Python = Get-Python

if (-not (Test-Path $Venv)) {
    if ($Python.Length -eq 2) {
        & $Python[0] $Python[1] -m venv $Venv
    } else {
        & $Python[0] -m venv $Venv
    }
}

$VenvPython = Join-Path $Venv "Scripts\python.exe"
$VenvPip = Join-Path $Venv "Scripts\pip.exe"
$Uvicorn = Join-Path $Venv "Scripts\uvicorn.exe"

& $VenvPip install -q -r (Join-Path $Backend "requirements.txt")

if (-not (Test-Path (Join-Path $Frontend "node_modules"))) {
    Push-Location $Frontend
    npm install
    Pop-Location
}

$Api = Start-Process -FilePath $Uvicorn -ArgumentList @(
    "app.main:app",
    "--host", $ApiHost,
    "--port", $ApiPort
) -WorkingDirectory $Backend -PassThru -NoNewWindow

$Ui = Start-Process -FilePath "npm" -ArgumentList @(
    "run", "dev", "--",
    "--host", $UiHost,
    "--port", $UiPort
) -WorkingDirectory $Frontend -PassThru -NoNewWindow

Write-Host "Quill UI:  http://$UiHost`:$UiPort"
Write-Host "Quill API: http://$ApiHost`:$ApiPort/health"

try {
    Wait-Process -Id $Api.Id, $Ui.Id
} finally {
    if (-not $Api.HasExited) { Stop-Process -Id $Api.Id -Force -ErrorAction SilentlyContinue }
    if (-not $Ui.HasExited) { Stop-Process -Id $Ui.Id -Force -ErrorAction SilentlyContinue }
}
