param(
    [switch]$Stop
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$server = Join-Path $root "server"
$web = Join-Path $root "web"
$python = Join-Path $server ".venv\Scripts\python.exe"
$stateFile = Join-Path $PSScriptRoot "ib-demo.processes.json"
$logDir = Join-Path $root "examples\ib_agents\.logs"

function Stop-DemoProcesses {
    if (-not (Test-Path $stateFile)) {
        Write-Host "No Windows banking demo process state found."
        return
    }

    $processes = Get-Content $stateFile -Raw | ConvertFrom-Json
    foreach ($entry in @($processes)) {
        $process = Get-Process -Id ([int]$entry.id) -ErrorAction SilentlyContinue
        if ($process) {
            Stop-Process -Id $process.Id
            Write-Host "Stopped $($entry.name) (PID $($process.Id))."
        }
    }
    Remove-Item $stateFile -Force
}

if ($Stop) {
    Stop-DemoProcesses
    exit 0
}

if (-not (Test-Path $python)) {
    throw "Python environment is missing. Run server setup from README.md first."
}
if (-not (Test-Path (Join-Path $root ".env"))) {
    throw "Missing .env. Copy .env.example to .env and configure the database and OpenAI key."
}

Get-Content (Join-Path $root ".env") | ForEach-Object {
    if ($_ -match '^\s*([^#=]+?)\s*=(.*)$') {
        $name = $Matches[1].Trim()
        $value = $Matches[2].Trim()
        if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        Set-Item "Env:$name" $value
    }
}

if (-not $env:OPENAI_API_KEY) {
    throw "OPENAI_API_KEY is missing from .env."
}
if (-not $env:DEMO_ADMIN_EMAIL -or -not $env:DEMO_ADMIN_PASSWORD) {
    throw "Set DEMO_ADMIN_EMAIL and DEMO_ADMIN_PASSWORD in .env."
}

New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$env:PYTHONPATH = "$root\examples\ib_agents;$root\examples\llm_agents;$root\examples"
$started = [System.Collections.Generic.List[object]]::new()

function Start-DemoProcess([string]$name, [string]$file, [string[]]$arguments, [string]$workingDirectory) {
    $stdout = Join-Path $logDir "$name.out.log"
    $stderr = Join-Path $logDir "$name.err.log"
    $process = Start-Process -FilePath $file -WorkingDirectory $workingDirectory `
        -ArgumentList $arguments -WindowStyle Hidden -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr -PassThru
    $started.Add([pscustomobject]@{ name = $name; id = $process.Id })
    return $process
}

function Test-Endpoint([string]$url) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3
        return $response.StatusCode -ge 200 -and $response.StatusCode -lt 500
    }
    catch {
        return $false
    }
}

function Wait-Endpoint([string]$url, [int]$attempts = 60) {
    for ($i = 0; $i -lt $attempts; $i++) {
        if (Test-Endpoint $url) {
            return
        }
        Start-Sleep -Seconds 1
    }
    throw "Timed out waiting for $url."
}

try {
    Push-Location $server
    try {
        & $python -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) {
            throw "Database migration failed."
        }
    }
    finally {
        Pop-Location
    }

    if (-not (Test-Endpoint "http://127.0.0.1:8000/healthz")) {
        Start-DemoProcess "api" $python @("-m", "uvicorn", "app.main:app", "--port", "8000") $server | Out-Null
        Wait-Endpoint "http://127.0.0.1:8000/healthz"
    }

    if (-not (Test-Endpoint "http://127.0.0.1:5173")) {
        Start-DemoProcess "web" "npm.cmd" @("run", "dev", "--", "--host", "127.0.0.1") $web | Out-Null
        Wait-Endpoint "http://127.0.0.1:5173"
    }

    $roles = @("valuation-analyst", "credit-risk", "contract-reviewer", "kyc-screener", "conflicts-checker")
    foreach ($role in $roles) {
        $port = switch ($role) {
            "valuation-analyst" { 9301 }
            "credit-risk" { 9302 }
            "contract-reviewer" { 9303 }
            "kyc-screener" { 9304 }
            "conflicts-checker" { 9305 }
        }
        if (-not (Test-Endpoint "http://127.0.0.1:$port/.well-known/agent-card.json")) {
            $env:ROLE = $role
            Start-DemoProcess "agent-$role" $python @("-m", "ib_server") $server | Out-Null
            Wait-Endpoint "http://127.0.0.1:$port/.well-known/agent-card.json"
        }
    }
    Remove-Item Env:ROLE -ErrorAction SilentlyContinue

    & $python -m ib_seed
    if ($LASTEXITCODE -ne 0) {
        throw "Banking demo seeding failed."
    }

    $started | ConvertTo-Json | Set-Content $stateFile
    Write-Host ""
    Write-Host "Investment-banking demo is ready at http://localhost:5173"
    Write-Host "Logs: $logDir"
    Write-Host "Stop only the processes started by this script with:"
    Write-Host "  powershell -ExecutionPolicy Bypass -File .\scripts\ib-demo.ps1 -Stop"
}
catch {
    foreach ($entry in $started) {
        $process = Get-Process -Id ([int]$entry.id) -ErrorAction SilentlyContinue
        if ($process) {
            Stop-Process -Id $process.Id
        }
    }
    throw
}
