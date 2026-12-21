param(
    [string]$ApiPort = "8001",
    [string]$FrontendPort = "5176"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendPath = Join-Path $ProjectRoot "backend"
$FrontendPath = Join-Path $ProjectRoot "frontend"
$PythonPath = Join-Path $ProjectRoot "venv\Scripts\python.exe"
$ApiUrl = "http://127.0.0.1:$ApiPort"
$FrontendUrl = "http://127.0.0.1:$FrontendPort"

if (-not (Test-Path -LiteralPath $PythonPath)) {
    throw "Python environment not found at $PythonPath. Create the venv and install backend/requirements.txt first."
}

function Test-HttpEndpoint {
    param([Parameter(Mandatory)][string]$Url)
    try {
        $null = Invoke-WebRequest -Uri $Url -TimeoutSec 2 -UseBasicParsing
        return $true
    }
    catch {
        return $false
    }
}

if (-not (Test-HttpEndpoint "$ApiUrl/health")) {
    $apiCommand = "& '$PythonPath' -m uvicorn app.main:app --reload --host 127.0.0.1 --port $ApiPort"
    Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-NoExit", "-NoLogo", "-ExecutionPolicy", "Bypass", "-Command", $apiCommand) `
        -WorkingDirectory $BackendPath -WindowStyle Normal | Out-Null
    Write-Host "Starting API at $ApiUrl ..."
}
else {
    Write-Host "API is already running at $ApiUrl."
}

if (-not (Test-HttpEndpoint "$FrontendUrl/")) {
    $frontendCommand = "npm run dev -- --host 127.0.0.1 --port $FrontendPort"
    Start-Process -FilePath "powershell.exe" `
        -ArgumentList @("-NoExit", "-NoLogo", "-ExecutionPolicy", "Bypass", "-Command", $frontendCommand) `
        -WorkingDirectory $FrontendPath -WindowStyle Normal | Out-Null
    Write-Host "Starting frontend at $FrontendUrl ..."
}
else {
    Write-Host "Frontend is already running at $FrontendUrl."
}

for ($attempt = 0; $attempt -lt 25; $attempt++) {
    if ((Test-HttpEndpoint "$FrontendUrl/") -and (Test-HttpEndpoint "$ApiUrl/health")) {
        break
    }
    Start-Sleep -Seconds 1
}

if (-not (Test-HttpEndpoint "$FrontendUrl/")) {
    Write-Warning "The frontend did not start. Check the frontend PowerShell window for errors."
}
else {
    Start-Process $FrontendUrl
}

if (-not (Test-HttpEndpoint "$ApiUrl/health")) {
    Write-Warning "The API did not start. Check the API PowerShell window and confirm PostgreSQL is running."
}

Write-Host "Frontend: $FrontendUrl"
Write-Host "API docs: $ApiUrl/docs"
Write-Host "Close the two server windows or press Ctrl+C in each to stop the project."
