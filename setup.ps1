$ErrorActionPreference = 'Stop'
$venv = Join-Path $env:USERPROFILE 'camera-match-venv'
py -3.10 -m venv $venv
if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 virtual environment creation failed.' }
& (Join-Path $venv 'Scripts\python.exe') -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
Write-Host 'Camera Match Python environment ready.'
