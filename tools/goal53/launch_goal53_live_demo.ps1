param(
    [string]$Executable = '.\artifacts\goal53-frontage-shipping-v807\Windows\RampLabViewer.exe',
    [string]$Scenario = '.\scenarios\internship_live_demo.yaml',
    [ValidateRange(1, 36)]
    [int]$PlaybackSpeed = 10,
    [string]$FixedCamera = '',
    [ValidateRange(15, 300)]
    [int]$StartupTimeoutSeconds = 180,
    [switch]$Windowed,
    [switch]$BaggageDetail,
    [switch]$Daylight
)

$ErrorActionPreference = 'Stop'
$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Push-Location $repositoryRoot
try {
    $resolvedExecutable = (Resolve-Path $Executable).Path
    $binaryDirectory = Join-Path (Split-Path $resolvedExecutable -Parent) 'RampLabViewer\Binaries\Win64'
    foreach ($binaryName in @('RampLabViewer-Win64-Shipping.exe', 'RampLabViewer.exe')) {
        $gameBinary = Join-Path $binaryDirectory $binaryName
        if (Test-Path -LiteralPath $gameBinary) {
            $resolvedExecutable = $gameBinary
            break
        }
    }
    $resolvedScenario = (Resolve-Path $Scenario).Path
    $runtimeDirectory = Split-Path $resolvedExecutable -Parent
    $runDirectory = Join-Path $repositoryRoot 'artifacts\goal53-live-demo'
    New-Item -ItemType Directory -Path $runDirectory -Force | Out-Null
    $runId = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $logPath = Join-Path $runDirectory "$runId.runtime.log"
    $firstFramePath = Join-Path $runDirectory "$runId.first-frame.png"
    $tracePath = Join-Path $runDirectory "$runId.presenter-trace.json"

    $arguments = @(
        '-NoSplash',
        '-ForceRes', '-ResX=1920', '-ResY=1200',
        '-RampLabDemoAirport', '-RampLabDemo', '-RampLabCompactControls', '-RampLabPresenterHUD',
        "-RampLabScenarioFile=`"$resolvedScenario`"",
        "-RampLabPlaybackSpeed=$PlaybackSpeed",
        '-NoTraceServer',
        '-DisablePlugins=UdpMessaging,TcpMessaging',
        '-UDPMESSAGING_TRANSPORT_ENABLE=0',
        "-RampLabScreenshot=`"$firstFramePath`"",
        '-RampLabScreenshotDelaySeconds=1', '-RampLabScreenshotSettleSeconds=1.5',
        "-RampLabPresenterTrace=`"$tracePath`"",
        "-abslog=`"$logPath`""
    )
    if ($FixedCamera) {
        if ($FixedCamera -notmatch '^[A-Za-z0-9_ ]+$') { throw 'Invalid camera preset.' }
        $arguments += "-RampLabCameraPreset=$($FixedCamera.Replace(' ', '_'))", '-RampLabFixedCamera'
    }
    if (-not $Daylight) { $arguments += '-RampLabCinematicLight' }
    if ($BaggageDetail) { $arguments += '-RampLabBaggageDetailCamera' }
    if ($Windowed) { $arguments += '-windowed' }
    else { $arguments += '-fullscreen' }

    $process = Start-Process -FilePath $resolvedExecutable -ArgumentList $arguments `
        -WorkingDirectory $runtimeDirectory -PassThru -WindowStyle Normal
    $deadline = [DateTime]::UtcNow.AddSeconds($StartupTimeoutSeconds)
    while ([DateTime]::UtcNow -lt $deadline) {
        if ($process.HasExited) {
            throw "Packaged demo exited during startup (exit $($process.ExitCode)). Log: $logPath"
        }
        if ((Test-Path -LiteralPath $firstFramePath) -and (Get-Item -LiteralPath $firstFramePath).Length -gt 4096) {
            [pscustomobject]@{
                Status = 'Ready: packaged viewport produced its first frame'
                ProcessId = $process.Id
                Lighting = $(if ($Daylight) { 'Daylight' } else { 'Warm afternoon' })
                PlaybackSpeed = $PlaybackSpeed
                Scenario = $resolvedScenario
                RuntimeLog = $logPath
                PresenterTrace = $tracePath
                FirstFrame = $firstFramePath
                Instructions = 'Viewer remains open with controls enabled. Close the RampLab window to end the demo.'
            }
            return
        }
        Start-Sleep -Milliseconds 250
        $process.Refresh()
    }

    if (-not $process.HasExited) {
        & taskkill.exe /PID $process.Id /T /F | Out-Null
    }
    throw "Packaged demo did not produce its startup frame within $StartupTimeoutSeconds seconds. Inspect: $logPath"
}
finally {
    Pop-Location
}
