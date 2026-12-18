$ErrorActionPreference = 'Stop'
Set-Location 'C:\Users\yggri\Projects\intake-container'

$pyExe = "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe"
if (-not (Test-Path $pyExe)) { throw "Python 3.13 not found at $pyExe" }
$ver = (& $pyExe -c "import sys; print('%d.%d.%d' % sys.version_info[:3])").Trim()
Write-Host "Python: $ver" -ForegroundColor Cyan
if ($ver -notmatch '^3\.13\.') { throw "Wrong Python version: $ver" }

if (-not (Test-Path .venv)) { & $pyExe -m venv .venv }
$py = (Resolve-Path '.\.venv\Scripts\python.exe').Path
& $py -m pip install --upgrade pip

$utf8 = New-Object System.Text.UTF8Encoding($false)
$p = Join-Path (Get-Location) 'pyproject.toml'
$toml = [System.IO.File]::ReadAllText($p)
$toml = $toml -replace 'typer>=0\.15,<1', 'typer>=0.16,<1'
[System.IO.File]::WriteAllText($p, $toml, $utf8)

& $py -m pip install -e ".[dev]"

if (-not (Test-Path .env)) { Copy-Item .env.example .env }

docker info *> $null
if ($LASTEXITCODE -ne 0) { throw "Docker daemon not running. Open Docker Desktop." }

docker compose up -d

$deadline = (Get-Date).AddMinutes(2); $status = 'starting'
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    $status = (docker inspect --format '{{.State.Health.Status}}' intake-postgres 2>$null)
    if ($status -eq 'healthy') { break }
}
if ($status -ne 'healthy') { throw "Postgres not healthy: $status" }
Write-Host "Postgres: healthy" -ForegroundColor Cyan

& .\.venv\Scripts\mt.exe version
& .\.venv\Scripts\mt.exe db migrate
& .\.venv\Scripts\mt.exe db health
& $py -m pytest tests/unit -q