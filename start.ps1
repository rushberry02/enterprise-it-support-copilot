# Run from PowerShell: .\start.ps1
# Keep this terminal open. Ctrl+C stops the three services started here.
[CmdletBinding()]
param([switch]$Check)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$rootPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
$backendRoot = Join-Path $projectRoot 'backend'
$backendPython = Join-Path $backendRoot '.venv\Scripts\python.exe'
$logRoot = Join-Path $projectRoot 'logs'
$started = [System.Collections.Generic.List[System.Diagnostics.Process]]::new()

$services = @(
    @{ Name = 'backend'; Python = $backendPython; Directory = $backendRoot; Port = 8020;
       Arguments = @('-u', '-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8020') },
    @{ Name = 'copilot'; Python = $rootPython; Directory = $projectRoot; Port = 8011;
       Arguments = @('-u', '-m', 'uvicorn', 'app.api.main:app', '--host', '127.0.0.1', '--port', '8011') },
    @{ Name = 'ui'; Python = $rootPython; Directory = $projectRoot; Port = 8503;
       Arguments = @('-u', '-m', 'streamlit', 'run', 'ui\streamlit_app.py', '--server.address', '127.0.0.1', '--server.port', '8503', '--server.headless', 'true', '--server.fileWatcherType', 'none') }
)

foreach ($pythonPath in @($rootPython, $backendPython)) {
    if (-not (Test-Path -LiteralPath $pythonPath -PathType Leaf)) {
        throw "Missing Python environment: $pythonPath. Install the project dependencies first."
    }
}

$busyPorts = @()
foreach ($service in $services) {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $service.Port)
    try { $listener.Start() }
    catch { $busyPorts += $service.Port }
    finally { $listener.Stop() }
}
if ($busyPorts.Count -gt 0) {
    throw "Cannot bind ports: $($busyPorts -join ', '). Stop the earlier project terminals with Ctrl+C, then run this script again."
}
if ($Check) {
    Write-Host 'Python environments found; ports 8020, 8011 and 8503 are available.'
    return
}

$environment = @{
    PYTHONUTF8 = '1'
    PYTHONIOENCODING = 'utf-8'
    MERIDIAN_BACKEND_URL = 'http://127.0.0.1:8020'
    API_URL = 'http://127.0.0.1:8011/ask'
    COPILOT_PUBLIC_URL = 'http://localhost:8503'
}
$previousEnvironment = @{}
try {
    foreach ($name in $environment.Keys) {
        $previousEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, 'Process')
        [Environment]::SetEnvironmentVariable($name, $environment[$name], 'Process')
    }
    New-Item -ItemType Directory -Path $logRoot -Force | Out-Null
    foreach ($service in $services) {
        $process = Start-Process -FilePath $service.Python -ArgumentList $service.Arguments `
            -WorkingDirectory $service.Directory -WindowStyle Hidden -PassThru `
            -RedirectStandardOutput (Join-Path $logRoot "$($service.Name).out.log") `
            -RedirectStandardError (Join-Path $logRoot "$($service.Name).err.log")
        $started.Add($process)
        Write-Host "Starting $($service.Name) on port $($service.Port)..."
    }
    Write-Host "App: http://localhost:8503"
    Write-Host "Logs: $logRoot"
    Write-Host 'Keep this terminal open. Press Ctrl+C to stop all three services.'
    while ($true) {
        foreach ($process in $started) {
            if ($process.HasExited) {
                throw "A service exited (PID $($process.Id), exit code $($process.ExitCode)). Check the logs in $logRoot."
            }
        }
        Start-Sleep -Seconds 1
    }
}
finally {
    foreach ($process in $started) {
        if (-not $process.HasExited) {
            Stop-Process -Id $process.Id -ErrorAction SilentlyContinue
        }
        $process.Dispose()
    }
    foreach ($name in $previousEnvironment.Keys) {
        [Environment]::SetEnvironmentVariable($name, $previousEnvironment[$name], 'Process')
    }
    Write-Host 'Launcher services stopped.'
}
