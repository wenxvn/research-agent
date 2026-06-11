param(
  [ValidateSet("setup", "api", "web")]
  [string]$Mode = "setup",
  [int]$ApiPort = 8000,
  [int]$WebPort = 3000,
  [string]$ApiBaseUrl = ""
)

$ErrorActionPreference = "Stop"

$RootDir = Resolve-Path (Join-Path $PSScriptRoot "..")
$ApiDir = Join-Path $RootDir "apps\api"
$WebDir = Join-Path $RootDir "apps\web"
$ApiVenvDir = Join-Path $ApiDir ".venv"
$ApiVenvPython = Join-Path $ApiVenvDir "Scripts\python.exe"
$ScriptPath = if ($PSCommandPath) { $PSCommandPath } else { $MyInvocation.MyCommand.Path }

if ([string]::IsNullOrWhiteSpace($ApiBaseUrl)) {
  $ApiBaseUrl = "http://localhost:$ApiPort"
}

function Write-Step {
  param([string]$Message)
  Write-Host ""
  Write-Host "==> $Message" -ForegroundColor Cyan
}

function Stop-WithMessage {
  param([string]$Message)
  Write-Host ""
  Write-Host "[ERROR] $Message" -ForegroundColor Red
  Read-Host "Press Enter to close this window"
  exit 1
}

function Test-PythonCandidate {
  param(
    [string]$Exe,
    [string[]]$BaseArgs
  )

  try {
    $allArgs = @()
    $allArgs += $BaseArgs
    $allArgs += @("-c", "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)")
    & $Exe @allArgs *> $null
    return $LASTEXITCODE -eq 0
  }
  catch {
    return $false
  }
}

function Assert-LastExitCode {
  param([string]$CommandName)

  if ($LASTEXITCODE -ne 0) {
    throw "$CommandName failed with exit code $LASTEXITCODE"
  }
}

function Test-ApiDependenciesReady {
  try {
    & $ApiVenvPython -c "from importlib import import_module; [import_module(m) for m in ('fastapi', 'uvicorn', 'sqlalchemy', 'pydantic', 'httpx', 'bs4')]" *> $null
    return $LASTEXITCODE -eq 0
  }
  catch {
    return $false
  }
}

function Test-WebDependenciesReady {
  try {
    Push-Location $WebDir
    try {
      node -e "require('next/package.json'); require('react/package.json'); require('react-dom/package.json')" *> $null
      return $LASTEXITCODE -eq 0
    }
    finally {
      Pop-Location
    }
  }
  catch {
    return $false
  }
}

function Get-PythonCommand {
  $candidates = @()

  if (Get-Command py -ErrorAction SilentlyContinue) {
    $candidates += [pscustomobject]@{ Exe = "py"; Args = @("-3.12") }
    $candidates += [pscustomobject]@{ Exe = "py"; Args = @("-3.13") }
    $candidates += [pscustomobject]@{ Exe = "py"; Args = @("-3.11") }
    $candidates += [pscustomobject]@{ Exe = "py"; Args = @("-3") }
  }

  if (Get-Command python -ErrorAction SilentlyContinue) {
    $candidates += [pscustomobject]@{ Exe = "python"; Args = @() }
  }

  if (Get-Command python3 -ErrorAction SilentlyContinue) {
    $candidates += [pscustomobject]@{ Exe = "python3"; Args = @() }
  }

  foreach ($candidate in $candidates) {
    if (Test-PythonCandidate -Exe $candidate.Exe -BaseArgs $candidate.Args) {
      return $candidate
    }
  }

  return $null
}

function Invoke-SelectedPython {
  param(
    [object]$PythonCommand,
    [string[]]$Args
  )

  $allArgs = @()
  $allArgs += $PythonCommand.Args
  $allArgs += $Args
  & $PythonCommand.Exe @allArgs
  Assert-LastExitCode $PythonCommand.Exe
}

function Quote-ProcessArgument {
  param([string]$Value)
  return '"' + $Value + '"'
}

function Ensure-EnvFile {
  $envPath = Join-Path $RootDir ".env"
  $examplePath = Join-Path $RootDir ".env.example"

  if (-not (Test-Path $envPath)) {
    Write-Step "Creating .env from .env.example"
    Copy-Item $examplePath $envPath
  }
}

function Ensure-ApiDependencies {
  $pythonCommand = Get-PythonCommand
  if ($null -eq $pythonCommand) {
    Stop-WithMessage "Python 3.11+ is required. Install Python 3.12 or 3.13 and run this script again."
  }

  if (-not (Test-Path $ApiVenvPython)) {
    Write-Step "Creating API virtual environment"
    Invoke-SelectedPython -PythonCommand $pythonCommand -Args @("-m", "venv", $ApiVenvDir)
  }

  $marker = Join-Path $ApiVenvDir ".deps-installed"
  $pyproject = Join-Path $ApiDir "pyproject.toml"
  if ((Test-Path $marker) -and ((Get-Item $pyproject).LastWriteTimeUtc -gt (Get-Item $marker).LastWriteTimeUtc)) {
    Write-Step "Installing API dependencies"
    Push-Location $ApiDir
    try {
      & $ApiVenvPython -m pip install --upgrade pip
      Assert-LastExitCode "pip install --upgrade pip"
      & $ApiVenvPython -m pip install -e ".[test]"
      Assert-LastExitCode "pip install -e .[test]"
    }
    finally {
      Pop-Location
    }
    Set-Content -Path $marker -Value (Get-Date -Format o)
    return
  }

  if (Test-ApiDependenciesReady) {
    Set-Content -Path $marker -Value (Get-Date -Format o)
    return
  }

  Write-Step "Installing API dependencies"
  Push-Location $ApiDir
  try {
    & $ApiVenvPython -m pip install --upgrade pip
    Assert-LastExitCode "pip install --upgrade pip"
    & $ApiVenvPython -m pip install -e ".[test]"
    Assert-LastExitCode "pip install -e .[test]"
  }
  finally {
    Pop-Location
  }
  Set-Content -Path $marker -Value (Get-Date -Format o)
}

function Ensure-WebDependencies {
  if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    Stop-WithMessage "npm is required. Install Node.js LTS and run this script again."
  }

  $nodeModules = Join-Path $WebDir "node_modules"
  $marker = Join-Path $nodeModules ".deps-installed"
  $packageJson = Join-Path $WebDir "package.json"
  $packageLock = Join-Path $WebDir "package-lock.json"
  $hasStaleMarker = (Test-Path $marker) -and (
    ((Get-Item $packageJson).LastWriteTimeUtc -gt (Get-Item $marker).LastWriteTimeUtc) -or
    ((Test-Path $packageLock) -and ((Get-Item $packageLock).LastWriteTimeUtc -gt (Get-Item $marker).LastWriteTimeUtc))
  )

  if ($hasStaleMarker) {
    Write-Step "Installing web dependencies"
    Push-Location $WebDir
    try {
      npm install
      Assert-LastExitCode "npm install"
    }
    finally {
      Pop-Location
    }
    Set-Content -Path $marker -Value (Get-Date -Format o)
    return
  }

  if (Test-WebDependenciesReady) {
    Set-Content -Path $marker -Value (Get-Date -Format o)
    return
  }

  Write-Step "Installing web dependencies"
  Push-Location $WebDir
  try {
    npm install
    Assert-LastExitCode "npm install"
  }
  finally {
    Pop-Location
  }
  Set-Content -Path $marker -Value (Get-Date -Format o)
}

function Start-Services {
  $scriptPathArgument = Quote-ProcessArgument $ScriptPath
  $apiBaseUrlArgument = Quote-ProcessArgument $ApiBaseUrl
  $apiArguments = "-NoExit -NoProfile -ExecutionPolicy Bypass -File $scriptPathArgument -Mode api -ApiPort $ApiPort -WebPort $WebPort -ApiBaseUrl $apiBaseUrlArgument"
  $webArguments = "-NoExit -NoProfile -ExecutionPolicy Bypass -File $scriptPathArgument -Mode web -ApiPort $ApiPort -WebPort $WebPort -ApiBaseUrl $apiBaseUrlArgument"

  Write-Step "Starting API on http://localhost:$ApiPort"
  Start-Process -FilePath "powershell.exe" -ArgumentList $apiArguments -WorkingDirectory $ApiDir

  Write-Step "Starting web app on http://localhost:$WebPort"
  Start-Process -FilePath "powershell.exe" -ArgumentList $webArguments -WorkingDirectory $WebDir

  Write-Host ""
  Write-Host "Research Agent is starting." -ForegroundColor Green
  Write-Host ""
  Write-Host "Web:    http://localhost:$WebPort"
  Write-Host "API:    http://localhost:$ApiPort"
  Write-Host "Health: http://localhost:$ApiPort/health"
  Write-Host ""
  Write-Host "Close the API and web PowerShell windows to stop the services."
  Write-Host ""
}

function Start-ApiService {
  Set-Location $ApiDir
  & $ApiVenvPython -m uvicorn app.main:app --reload --port $ApiPort
  Assert-LastExitCode "uvicorn"
}

function Start-WebService {
  Set-Location $WebDir
  $env:NEXT_PUBLIC_API_BASE_URL = $ApiBaseUrl
  npm run dev -- --port $WebPort
  Assert-LastExitCode "npm run dev"
}

try {
  if ($Mode -eq "api") {
    Start-ApiService
    return
  }

  if ($Mode -eq "web") {
    Start-WebService
    return
  }

  Set-Location $RootDir
  Ensure-EnvFile
  Ensure-ApiDependencies
  Ensure-WebDependencies
  Start-Services
  Read-Host "Press Enter to close this setup window"
}
catch {
  Stop-WithMessage $_.Exception.Message
}
