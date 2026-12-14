<#
.SYNOPSIS
    Opens one tiled browser window per Project Lighthouse participant (Dan Whitaker,
    Priya Nair, Carla Mendes, and Lighthouse Admin), each in its own isolated browser profile.

.DESCRIPTION
    Setu keeps the sign-in token in browser localStorage, so tabs of the same browser profile
    share one identity. Opening each person with a dedicated --user-data-dir lets you display
    all four perspectives side-by-side from http://localhost:5173.

    Run scripts\lighthouse-demo.ps1 first: it starts the servers, seeds the rooms, and writes
    the cast file read by this script.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\open_demo_screens.ps1
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\scripts\open_demo_screens.ps1 -Browser chrome -Only dan,carla
#>
param(
    [string] $CastFile = (Join-Path $env:TEMP "setu-lighthouse-cast.json"),
    [ValidateSet("edge", "chrome")] [string] $Browser = "edge",
    [string[]] $Only = @(),
    [switch] $NoTile
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $CastFile)) {
    throw "No Project Lighthouse cast file found ($CastFile). Run scripts\lighthouse-demo.ps1 first."
}
$demo = Get-Content $CastFile -Raw | ConvertFrom-Json
$people = @($demo.cast | Where-Object { $Only.Count -eq 0 -or $Only -contains $_.key })
if ($people.Count -eq 0) {
    throw "Nobody to open. -Only takes: $(($demo.cast | ForEach-Object key) -join ', ')"
}

$candidates = if ($Browser -eq "edge") {
    @(
        (Join-Path ${env:ProgramFiles(x86)} "Microsoft\Edge\Application\msedge.exe"),
        (Join-Path $env:ProgramFiles "Microsoft\Edge\Application\msedge.exe")
    )
} else {
    @(
        (Join-Path $env:ProgramFiles "Google\Chrome\Application\chrome.exe"),
        (Join-Path ${env:ProgramFiles(x86)} "Google\Chrome\Application\chrome.exe"),
        (Join-Path $env:LOCALAPPDATA "Google\Chrome\Application\chrome.exe")
    )
}
$exe = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $exe) {
    throw "Could not find $Browser. Try -Browser $(if ($Browser -eq 'edge') { 'chrome' } else { 'edge' })."
}

Add-Type -AssemblyName System.Windows.Forms
$area = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$cols = [math]::Ceiling([math]::Sqrt($people.Count))
$rows = [math]::Ceiling($people.Count / $cols)
$width = [math]::Floor($area.Width / $cols)
$height = [math]::Floor($area.Height / $rows)

$profiles = Join-Path $env:LOCALAPPDATA "SetuDemo\lighthouse-profiles"
for ($i = 0; $i -lt $people.Count; $i++) {
    $p = $people[$i]
    $profileDir = Join-Path $profiles $p.key
    New-Item -ItemType Directory -Force -Path $profileDir | Out-Null

    $hashIdx = $p.start.IndexOf("#")
    $hash = if ($hashIdx -ge 0) { $p.start.Substring($hashIdx) } else { "" }
    $url = "$($demo.web_url)/?as=$([uri]::EscapeDataString($p.email))$hash"

    $arguments = @(
        "--user-data-dir=`"$profileDir`"",
        "--no-first-run",
        "--no-default-browser-check",
        "--new-window"
    )
    if (-not $NoTile) {
        $x = $area.X + ($i % $cols) * $width
        $y = $area.Y + [math]::Floor($i / $cols) * $height
        $arguments += "--window-position=$x,$y"
        $arguments += "--window-size=$width,$height"
    }
    $arguments += "`"$url`""
    Start-Process -FilePath $exe -ArgumentList $arguments | Out-Null
    Start-Sleep -Milliseconds 350
}

Write-Host ""
Write-Host "Opened $($people.Count) windows. Sign in with password '$($demo.password)' (emails are pre-filled):"
foreach ($p in $people) {
    Write-Host ("  {0,-18} {1,-25} {2}" -f $p.name, $p.email, $p.role)
}
