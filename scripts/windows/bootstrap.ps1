# Bootstrap the Windows environment: Python backend + Rust endpoint agent.
# The Rust agent is Windows-only; Linux/Codespaces use scripts/linux/bootstrap.sh.

[CmdletBinding()]
param(
    [switch]$WithServices,
    [switch]$SkipRust
)

$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)

function Write-Info([string]$Message) {
    Write-Host "[mdr] $Message" -ForegroundColor Cyan
}

function Write-Warn([string]$Message) {
    Write-Host "[mdr][warn] $Message" -ForegroundColor Yellow
}

function Resolve-Python {
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        return (& $python.Source -c "import sys; print(sys.executable)").Trim()
    }

    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        return (& $py.Source -3.12 -c "import sys; print(sys.executable)").Trim()
    }

    throw "Python 3.12+ not found. Install it or use scripts/linux/bootstrap.sh in Codespaces."
}

$PythonExe = Resolve-Python
$Version = (& $PythonExe -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')").Trim()
$Parts = $Version.Split('.')
$Major = [int]$Parts[0]
$Minor = [int]$Parts[1]
if ($Major -lt 3 -or ($Major -eq 3 -and $Minor -lt 12)) {
    throw "Python >= 3.12 required, found $Version"
}
Write-Info "using Python $Version ($PythonExe)"

$VenvDir = Join-Path $RepoRoot '.venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
if (-not (Test-Path $VenvPython)) {
    Write-Info "creating virtualenv .venv"
    & $PythonExe -m venv $VenvDir
}

& $VenvPython -m pip install --upgrade pip
$EditableSpec = $RepoRoot + "[dev]"
& $VenvPython -m pip install -e $EditableSpec

$EnvFile = Join-Path $RepoRoot '.env'
$EnvExample = Join-Path $RepoRoot '.env.example'
if (-not (Test-Path $EnvFile) -and (Test-Path $EnvExample)) {
    Copy-Item -Path $EnvExample -Destination $EnvFile
    Write-Info "created .env from .env.example"
}

if (-not $SkipRust) {
    $cargo = Get-Command cargo -ErrorAction SilentlyContinue
    if ($cargo) {
        Write-Info ("cargo detected: " + ((cargo --version) -join ' '))
    }
    else {
        Write-Warn "cargo not found. Install the Rust toolchain to validate the Windows agent."
    }
}

if ($WithServices) {
    $docker = Get-Command docker -ErrorAction SilentlyContinue
    if ($docker) {
        $ComposeFile = Join-Path $RepoRoot 'deploy\compose\dev.yml'
        Write-Info "starting dev services (Postgres + Redis)"
        & docker compose -f $ComposeFile up -d
    }
    else {
        Write-Warn "docker not found; skipping dev services (integration tests will be skipped)."
    }
}

Write-Info "bootstrap complete. Next: .\scripts\windows\validate.ps1 -Milestone F0"
