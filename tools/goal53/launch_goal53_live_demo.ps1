param(
    [string]$Executable = '',
    [string]$Scenario = '.\scenarios\internship_live_demo.yaml',
    [ValidateRange(1, 36)]
    [int]$PlaybackSpeed = 10,
    [string]$FixedCamera = '',
    [ValidateRange(15, 300)]
    [int]$StartupTimeoutSeconds = 180,
    [switch]$Windowed,
    [switch]$BaggageDetail = $true,
    [switch]$Daylight,
    [switch]$ResolveOnly
)

$ErrorActionPreference = 'Stop'
$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Push-Location $repositoryRoot
try {
    if (-not $Executable) {
        $candidates = @(
            '.\artifacts\a52\Windows\RampLabViewer.exe',
            '.\artifacts\a49\Windows\RampLabViewer.exe',
            '.\artifacts\a48\Windows\RampLabViewer.exe',
            '.\artifacts\a46\Windows\RampLabViewer.exe',
            '.\artifacts\a45\Windows\RampLabViewer.exe',
            '.\artifacts\a45\Windows\RampLabViewer.exe',
            '.\artifacts\a41\Windows\RampLabViewer.exe',
            '.\artifacts\a40\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-boarding-v1002\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-recovery-hud-v984\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-frontage-v951\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-swept-tail-v948\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-live-demo-package\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-cockpit-v900\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-court-v888\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-waterline-v884\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-glazing-v879\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-snapshot-interpolation-v876\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-service-pose-v873\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-panorama-v870\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-terminal-parking-v861\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-civic-terminal-v860\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-continuous-apron-v857\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-apron-ready-v856\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-remote-aircraft-shipping-v851\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-regional-v850d-stage\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-pearl-shipping-v847\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-dual-nose-shipping-v846\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-fuel-shipping-v845\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-telemetry-shipping-v842\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-haze-shipping-v840\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-hero-shipping-v839\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-scroll-shipping-v838\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-presenter-shipping-local\Windows\RampLabViewer.exe',
            '.\artifacts\goal53-frontage-shipping-v807\Windows\RampLabViewer.exe'
        )
        $Executable = $candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
        if ($Executable -and $Executable -notlike '*\a52\*') {
            Write-Warning 'The current presentation build was not found. The selected fallback may differ from the recorded film.'
        }
        if (-not $Executable) {
            throw 'No packaged viewer found. Follow docs/goal53-internship-demo-runbook.md or pass -Executable.'
        }
    }
    if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
        throw "Packaged viewer not found: $Executable"
    }
    $resolvedExecutable = (Resolve-Path -LiteralPath $Executable).Path
    $binaryDirectory = Join-Path (Split-Path $resolvedExecutable -Parent) 'RampLabViewer\Binaries\Win64'
    foreach ($binaryName in @('RampLabViewer-Win64-Shipping.exe', 'RampLabViewer.exe')) {
        $gameBinary = Join-Path $binaryDirectory $binaryName
        if (Test-Path -LiteralPath $gameBinary) {
            $resolvedExecutable = $gameBinary
            break
        }
    }
    if ($ResolveOnly) {
        Write-Output $resolvedExecutable
        return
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
