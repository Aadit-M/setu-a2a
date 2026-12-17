<#
.SYNOPSIS
    Starts everything for the Project Lighthouse live demo and opens 4 tiled browser windows
    (Dan Whitaker, Priya Nair, Carla Mendes, and Lighthouse Admin).

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1 -Browser chrome
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1 -NoBrowser
    (start and seed everything, open no windows; open them later with open_demo_screens.ps1)
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1 -Stop
#>
param(
    [switch] $Stop,
    [switch] $SingleWindow,
    [switch] $NoBrowser,
    [ValidateSet("edge", "chrome")] [string] $Browser = "edge"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$server = Join-Path $root "server"
$web = Join-Path $root "web"
$python = Join-Path $server ".venv\Scripts\python.exe"
$envFile = Join-Path $root ".env"
$stateFile = Join-Path $PSScriptRoot "lighthouse-demo.processes.json"
$castFile = Join-Path $env:TEMP "setu-lighthouse-cast.json"
$logDir = Join-Path $root "examples\lighthouse\.logs"

function Read-DemoState {
    # Flattens entries, including the {"value": [...]} wrapper that older runs wrote.
    if (-not (Test-Path $stateFile)) { return @() }
    $raw = Get-Content $stateFile -Raw
    if (-not $raw -or -not $raw.Trim()) { return @() }
    $result = [System.Collections.Generic.List[object]]::new()
    # PowerShell 5.1 returns a JSON array as one object; assigning it and looping enumerates it.
    $parsed = $raw | ConvertFrom-Json
    foreach ($item in $parsed) {
        if ($item.PSObject.Properties.Name -contains "value") {
            foreach ($inner in @($item.value)) { $result.Add($inner) }
        } elseif ($item.PSObject.Properties.Name -contains "id") {
            $result.Add($item)
        }
    }
    return $result.ToArray()
}

function Stop-DemoProcesses {
    if (-not (Test-Path $stateFile)) {
        Write-Host "No Project Lighthouse process state found."
        return
    }
    foreach ($entry in (Read-DemoState)) {
        $id = [int]$entry.id
        if ($id -le 0) { continue }
        if (Get-Process -Id $id -ErrorAction SilentlyContinue) {
            # /T kills the whole tree: the saved PID is a launcher (venv python.exe, npm.cmd)
            # and the real server is its child.
            & taskkill.exe /PID $id /T /F | Out-Null
            Write-Host "Stopped $($entry.name) (PID $id and its children)."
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
if (-not (Test-Path $envFile)) {
    throw "Missing $envFile. Copy .env.example to .env and configure DATABASE_URL and demo admin."
}

Get-Content $envFile | ForEach-Object {
    if ($_ -match '^\s*([^#=]+?)\s*=(.*)$') {
        $name = $Matches[1].Trim()
        $value = $Matches[2].Trim()
        if ($value.Length -ge 2 -and (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'")))) {
            $value = $value.Substring(1, $value.Length - 2)
        }
        Set-Item "Env:$name" $value
    }
}

if (-not $env:DEMO_ADMIN_EMAIL -or -not $env:DEMO_ADMIN_PASSWORD) {
    throw "Set DEMO_ADMIN_EMAIL and DEMO_ADMIN_PASSWORD in .env before running the demo."
}

$postgres = Get-Service -Name "postgresql-x64-*" -ErrorAction SilentlyContinue |
    Where-Object Status -ne "Running" |
    Select-Object -First 1
if ($postgres) {
    Start-Service $postgres.Name
    $postgres.WaitForStatus("Running", [TimeSpan]::FromSeconds(30))
}

# Postgres installed without a Windows service (e.g. scoop): start it with pg_ctl if nothing
# is listening on 5432 yet.
$pgListening = Get-NetTCPConnection -State Listen -LocalPort 5432 -ErrorAction SilentlyContinue
if (-not $pgListening) {
    $pgData = [Environment]::GetEnvironmentVariable("PGDATA", "User")
    $pgCtl = Get-Command pg_ctl.exe -ErrorAction SilentlyContinue
    if (-not $pgCtl -and $pgData) {
        $candidate = Join-Path (Split-Path -Parent $pgData) "bin\pg_ctl.exe"
        if (Test-Path $candidate) { $pgCtl = Get-Item $candidate }
    }
    if ($pgCtl -and $pgData -and (Test-Path (Join-Path $pgData "PG_VERSION"))) {
        $pgCtlPath = if ($pgCtl.Source) { $pgCtl.Source } else { $pgCtl.FullName }
        Write-Host "Starting PostgreSQL from $pgData ..."
        # Detached: the postmaster outlives pg_ctl and would hold an inherited pipe open forever.
        $pgLog = Join-Path (Split-Path -Parent $pgData) "pg.log"
        $pgProc = Start-Process -FilePath $pgCtlPath -ArgumentList @("-D", "`"$pgData`"", "-l", "`"$pgLog`"", "start") `
            -WindowStyle Hidden -PassThru
        $pgProc.WaitForExit(30000) | Out-Null
        for ($i = 0; $i -lt 30 -and -not (Get-NetTCPConnection -State Listen -LocalPort 5432 -ErrorAction SilentlyContinue); $i++) {
            Start-Sleep -Seconds 1
        }
        if (-not (Get-NetTCPConnection -State Listen -LocalPort 5432 -ErrorAction SilentlyContinue)) {
            throw "Could not start PostgreSQL with pg_ctl (see $pgLog)."
        }
    }
}

New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$env:PYTHONPATH = "$root\examples"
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

    $agentPorts = @(
        @{ name = "deal-analyst"; port = 9401 },
        @{ name = "research-analyst"; port = 9402 },
        @{ name = "compliance-reviewer"; port = 9403 }
    )
    $needAgents = $false
    foreach ($a in $agentPorts) {
        if (-not (Test-Endpoint "http://127.0.0.1:$($a.port)/.well-known/agent-card.json")) {
            $needAgents = $true
        }
    }
    if ($needAgents) {
        foreach ($a in $agentPorts) {
            if (-not (Test-Endpoint "http://127.0.0.1:$($a.port)/.well-known/agent-card.json")) {
                $env:ROLE = $a.name
                Start-DemoProcess "agent-$($a.name)" $python @("-m", "lighthouse.lighthouse_server") $server | Out-Null
                Wait-Endpoint "http://127.0.0.1:$($a.port)/.well-known/agent-card.json"
            }
        }
        Remove-Item Env:ROLE -ErrorAction SilentlyContinue
    }

    Remove-Item $castFile -ErrorAction SilentlyContinue
    Push-Location $server
    try {
        & $python -m lighthouse.lighthouse_seed --web-url "http://localhost:5173" --cast-file $castFile
        if ($LASTEXITCODE -ne 0) {
            throw "Project Lighthouse seeding failed."
        }
    }
    finally {
        Pop-Location
    }

    # Keep only entries that are still running, so stale PIDs never get reused by -Stop.
    $all = [System.Collections.Generic.List[object]]::new()
    foreach ($entry in (Read-DemoState)) {
        if (Get-Process -Id ([int]$entry.id) -ErrorAction SilentlyContinue) { $all.Add($entry) }
    }
    foreach ($entry in $started) { $all.Add($entry) }
    ConvertTo-Json -InputObject $all.ToArray() | Set-Content $stateFile

    $cast = Get-Content $castFile -Raw | ConvertFrom-Json
    Write-Host ""
    Write-Host "Project Lighthouse is ready at http://localhost:5173 (password: $($cast.password))"
    Write-Host "Logs: $logDir"
    Write-Host "Stop the processes started by this script with:"
    Write-Host "  powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1 -Stop"
    Write-Host ""

    if ($NoBrowser) {
        Write-Host "Open the four windows when ready with:"
        Write-Host "  powershell -ExecutionPolicy Bypass -File .\scripts\open_demo_screens.ps1"
    } elseif ($SingleWindow) {
        Start-Process $cast.deal_room_url
        Write-Host "Opened Dan's deal room in your default browser."
    } else {
        & (Join-Path $PSScriptRoot "open_demo_screens.ps1") -CastFile $castFile -Browser $Browser
    }
}
catch {
    foreach ($entry in $started) {
        if (Get-Process -Id ([int]$entry.id) -ErrorAction SilentlyContinue) {
            & taskkill.exe /PID ([int]$entry.id) /T /F | Out-Null
        }
    }
    throw
}
