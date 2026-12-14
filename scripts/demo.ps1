$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$server = Join-Path $root "server"
$web = Join-Path $root "web"
$python = Join-Path $server ".venv\Scripts\python.exe"
$envFile = Join-Path $root ".env"
$logFile = Join-Path $env:TEMP "setu-demo-$([guid]::NewGuid().ToString('N')).log"
$errorFile = Join-Path $env:TEMP "setu-demo-$([guid]::NewGuid().ToString('N')).error.log"

if (-not (Test-Path $python)) {
    throw "Setu's Python environment is missing. Run the server setup from README.md first."
}
if (-not (Test-Path $envFile)) {
    throw "Missing $envFile. Copy .env.example to .env and configure the database and demo admin."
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

Push-Location $server
try {
    & $python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        throw "Database migration failed."
    }
    & $python (Join-Path $root "scripts\retire_demo_identities.py")
    if ($LASTEXITCODE -ne 0) {
        throw "Retiring previous demo identities failed."
    }
}
finally {
    Pop-Location
}

function Test-HttpEndpoint([string] $url) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $url -TimeoutSec 3
        return $response.StatusCode -ge 200 -and $response.StatusCode -lt 500
    }
    catch {
        return $false
    }
}

if (-not (Test-HttpEndpoint "http://127.0.0.1:8000/healthz")) {
    Start-Process -FilePath $python -WorkingDirectory $server -ArgumentList @("-m", "uvicorn", "app.main:app", "--reload", "--port", "8000") | Out-Null
    for ($i = 0; $i -lt 30 -and -not (Test-HttpEndpoint "http://127.0.0.1:8000/healthz"); $i++) {
        Start-Sleep -Seconds 1
    }
}
if (-not (Test-HttpEndpoint "http://127.0.0.1:8000/healthz")) {
    throw "Setu API did not become ready on port 8000."
}

if (-not (Test-HttpEndpoint "http://127.0.0.1:5173")) {
    Start-Process -FilePath "npm.cmd" -WorkingDirectory $web -ArgumentList @("run", "dev", "--", "--host", "127.0.0.1") | Out-Null
    for ($i = 0; $i -lt 30 -and -not (Test-HttpEndpoint "http://127.0.0.1:5173"); $i++) {
        Start-Sleep -Seconds 1
    }
}
if (-not (Test-HttpEndpoint "http://127.0.0.1:5173")) {
    throw "Setu web UI did not become ready on port 5173."
}

$env:PYTHONPATH = Join-Path $root "examples"
$riskPort = 9101
$compliancePort = 9102
function Test-PortBusy([int] $port) {
    return Test-NetConnection -ComputerName 127.0.0.1 -Port $port -InformationLevel Quiet -WarningAction SilentlyContinue
}
while (Test-PortBusy $riskPort) {
    $riskPort++
}
while ($compliancePort -eq $riskPort -or (Test-PortBusy $compliancePort)) {
    $compliancePort++
}
$demo = Start-Process -FilePath $python -WorkingDirectory $server `
    -ArgumentList @("-u", "-m", "cross_department.run_demo", "--interactive", "--web-url", "http://localhost:5173", "--risk-port", $riskPort, "--compliance-port", $compliancePort) `
    -RedirectStandardOutput $logFile -RedirectStandardError $errorFile -PassThru

$roomUrl = $null
for ($i = 0; $i -lt 60 -and -not $roomUrl; $i++) {
    Start-Sleep -Seconds 1
    if (Test-Path $logFile) {
        $roomUrl = Select-String -Path $logFile -Pattern "Open (http://localhost:5173/#/rooms/[a-f0-9-]+)" |
            Select-Object -First 1 |
            ForEach-Object { $_.Matches[0].Groups[1].Value }
    }
    if ($demo.HasExited) {
        $details = if (Test-Path $errorFile) { Get-Content $errorFile -Raw } else { "No error output." }
        throw "The demo process exited before creating a room. $details"
    }
}
if (-not $roomUrl) {
    throw "The demo room was not created. See $logFile."
}

Start-Process $roomUrl
Write-Host "Setu demo is ready. The room was opened in your browser."
Write-Host "Demo users use password: demo-password-123"
Write-Host "Demo output: $logFile"
