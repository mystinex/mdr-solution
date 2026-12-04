# Milestone-aware validation for Windows: Python backend + Rust endpoint agent.
# The Rust agent is Windows-only and is NOT part of the Linux/Codespaces checks.

[CmdletBinding()]
param(
    [ValidateSet('F0', 'F1', 'F2', 'F3', 'F4', 'F5', 'all')]
    [string]$Milestone = 'all',
    [switch]$WithServices,
    [switch]$SkipRust,
    [switch]$Fast
)

$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent (Split-Path -Parent $ScriptDir)
$Python = Join-Path $RepoRoot '.venv\Scripts\python.exe'

function Write-Info([string]$Message) {
    Write-Host "[mdr] $Message" -ForegroundColor Cyan
}

function Write-Warn([string]$Message) {
    Write-Host "[mdr][warn] $Message" -ForegroundColor Yellow
}

function Invoke-Check([string]$Label, [scriptblock]$Action) {
    Write-Info "==> $Label"
    & $Action
    if ($LASTEXITCODE -ne 0) {
        throw ("Failed: {0} (exit {1})" -f $Label, $LASTEXITCODE)
    }
}

if (-not (Test-Path $Python)) {
    throw "Virtualenv not found. Run .\scripts\windows\bootstrap.ps1 first."
}

$Artifacts = Join-Path $RepoRoot '.artifacts'
New-Item -ItemType Directory -Force -Path $Artifacts | Out-Null
$Log = Join-Path $Artifacts ("windows-validate-{0}.log" -f (Get-Date -Format 'yyyyMMdd-HHmmss'))

$TranscriptStarted = $false
try {
    Start-Transcript -Path $Log -Force | Out-Null
    $TranscriptStarted = $true
}
catch {
    Write-Warn "could not start transcript: $($_.Exception.Message)"
}

try {
    Push-Location $RepoRoot

    Write-Info "milestone=$Milestone with_services=$WithServices skip_rust=$SkipRust fast=$Fast"
    Write-Info "log=$Log"

    Invoke-Check 'ruff check' { & $Python -m ruff check . }
    Invoke-Check 'ruff format --check' { & $Python -m ruff format --check . }
    Invoke-Check 'mypy src' { & $Python -m mypy src }
    Invoke-Check 'pytest tests/unit' {
        & $Python -m pytest tests/unit -q "--junitxml=$Artifacts\junit-unit.xml"
    }
    Invoke-Check 'validate contracts' { & $Python tools/validate_contracts.py }

    if (-not $Fast) {
        Invoke-Check 'dependency audit' { & $Python -m pip_audit --skip-editable }
    }
    else {
        Write-Warn "skipping dependency audit (-Fast)"
    }

    if (-not $SkipRust) {
        if (Get-Command cargo -ErrorAction SilentlyContinue) {
            Invoke-Check 'cargo check (agent)' { cargo check --manifest-path agent/Cargo.toml }
            Invoke-Check 'cargo test (agent)' { cargo test --manifest-path agent/Cargo.toml }
        }
        else {
            Write-Warn "cargo not found; skipping Rust agent validation"
        }
    }
    else {
        Write-Warn "skipping Rust agent validation (-SkipRust)"
    }

    $NeedsIntegration = @('F1', 'F2', 'F3', 'F4', 'F5', 'all') -contains $Milestone
    if ($NeedsIntegration) {
        $IntegrationMarker = 'integration'
        switch ($Milestone) {
            'F1' { $IntegrationMarker = 'integration and f1' }
            'F2' { $IntegrationMarker = 'integration and f2' }
            'F3' { $IntegrationMarker = 'integration and f3' }
            'F4' { $IntegrationMarker = 'integration and f4' }
            'F5' { $IntegrationMarker = 'integration and f5' }
        }

        $Docker = Get-Command docker -ErrorAction SilentlyContinue
        if ($WithServices -and $Docker) {
            $ComposeFile = Join-Path $RepoRoot 'deploy\compose\dev.yml'
            & docker compose -f $ComposeFile up -d
            Invoke-Check 'pytest tests/integration' {
                & $Python -m pytest tests/integration -q -m $IntegrationMarker "--junitxml=$Artifacts\junit-integration.xml"
            }
        }
        else {
            Write-Warn "integration tests skipped; pass -WithServices with Docker Desktop to run them"
        }
    }

    Write-Info "validation passed for milestone $Milestone"
}
finally {
    Pop-Location
    if ($TranscriptStarted) {
        Stop-Transcript | Out-Null
    }
}
