param(
    [Parameter(Mandatory = $true)][string]$Executable,
    [ValidateRange(30, 300)][int]$TimeoutSeconds = 100
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Push-Location $root
try {
    $launcher = (Resolve-Path -LiteralPath $Executable).Path
    $binary = Join-Path (Split-Path $launcher -Parent) 'RampLabViewer/Binaries/Win64/RampLabViewer.exe'
    if (-not (Test-Path -LiteralPath $binary)) { throw 'Development binary is missing.' }
    $scenario = (Resolve-Path 'scenarios/internship_live_demo.yaml').Path
    $directory = Join-Path $root 'artifacts/goal53-camera-hold-check'
    New-Item -ItemType Directory -Path $directory -Force | Out-Null
    $id = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $log = Join-Path $directory "$id.runtime.log"
    $arguments = @('-windowed', '-ForceRes', '-ResX=1280', '-ResY=1000', '-NoSplash',
        '-RampLabDemoAirport', '-RampLabDemo', '-RampLabCompactControls', '-RampLabPresenterHUD',
        '-RampLabCameraHoldCheck', "-RampLabScenarioFile=`"$scenario`"", '-RampLabPlaybackSpeed=10',
        '-DisablePlugins=UdpMessaging,TcpMessaging', '-UDPMESSAGING_TRANSPORT_ENABLE=0', "-abslog=`"$log`"")
    $process = Start-Process -FilePath $binary -ArgumentList $arguments -WorkingDirectory (Split-Path $binary -Parent) -PassThru
    try {
        if (-not $process.WaitForExit($TimeoutSeconds * 1000)) { throw 'Camera hold check timed out.' }
        $result = Select-String -LiteralPath $log -Pattern 'Presenter camera hold check: (PASSED|FAILED)' | Select-Object -Last 1
        if ($process.ExitCode -ne 0 -or -not $result -or $result.Line -notmatch 'check: PASSED') {
            throw "Camera hold check failed. Log: $log"
        }
        [pscustomobject]@{
            status = 'Packaged camera hold and director resume passed'
            binary_sha256 = (Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash
            runtime_log = $log
            runtime_log_sha256 = (Get-FileHash -LiteralPath $log -Algorithm SHA256).Hash
            observed_result = $result.Line
            ui_clicks_tested = $false
        }
    } finally {
        if (-not $process.HasExited) { & taskkill.exe /PID $process.Id /T /F | Out-Null }
    }
} finally { Pop-Location }
