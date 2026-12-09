param(
    [Parameter(Mandatory = $true)][string]$Executable,
    [Parameter(Mandatory = $true)][string]$Scenario,
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [Parameter(Mandatory = $true)][string]$Label,
    [string]$Camera = 'Airport Overview',
    [ValidateRange(15, 600)][int]$RecordSeconds = 60,
    [ValidateRange(1, 60)][int]$ScreenshotDelaySeconds = 10
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$requested = (Resolve-Path $Executable).Path
$scenarioPath = (Resolve-Path $Scenario).Path
$out = [IO.Path]::GetFullPath((Join-Path $repo $OutputDirectory))
if ($Label -notmatch '^[A-Za-z0-9_-]+$') { throw 'Label may contain only letters, digits, hyphens, and underscores.' }
if ([string]::IsNullOrWhiteSpace($Camera)) { throw 'Camera must not be empty.' }
New-Item -ItemType Directory -Force -Path $out | Out-Null

$game = Join-Path (Split-Path $requested -Parent) (([IO.Path]::GetFileNameWithoutExtension($requested)) + '\Binaries\Win64\' + [IO.Path]::GetFileName($requested))
if (-not (Test-Path -LiteralPath $game)) { $game = $requested }
if (-not (Test-Path -LiteralPath $game)) { throw "Packaged Win64 game not found: $game" }
$gameDir = Split-Path $game -Parent
$projectSaved = Join-Path (Split-Path (Split-Path $gameDir -Parent) -Parent) 'Saved'
$log = Join-Path $out "$Label.runtime.log"
$image = Join-Path $out "$Label.png"
$index = Join-Path $out "$Label.index.json"
foreach ($path in @($log, $image, $index)) {
    if (Test-Path -LiteralPath $path) { throw "Refusing to overwrite existing output: $path" }
}

$psi = [Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $game
$psi.WorkingDirectory = $gameDir
$psi.UseShellExecute = $false
foreach ($arg in @(
    '-windowed', '-ForceRes', '-ResX=1920', '-ResY=1200', '-NoSplash',
    '-RampLabDemoAirport', '-RampLabPlaybackSpeed=10', '-RampLabHideControlPanel',
    '-logPSO', "-RampLabScenarioFile=$scenarioPath", "-RampLabScreenshot=$image",
    "-RampLabCameraPreset=$Camera", "-RampLabScreenshotDelaySeconds=$ScreenshotDelaySeconds",
    '-RampLabScreenshotSettleSeconds=1.5', "-abslog=$log"
)) { [void]$psi.ArgumentList.Add($arg) }

$startedUtc = [DateTime]::UtcNow
$timer = [Diagnostics.Stopwatch]::StartNew()
$process = [Diagnostics.Process]::Start($psi)
try {
    $screenshotDeadline = [DateTime]::UtcNow.AddMinutes(10)
    while ([DateTime]::UtcNow -lt $screenshotDeadline) {
        if ($process.HasExited) { throw "Packaged game exited $($process.ExitCode) before the screenshot was captured." }
        if ((Test-Path -LiteralPath $image) -and (Get-Item -LiteralPath $image).Length -gt 10000) { break }
        Start-Sleep -Milliseconds 500
    }
    if (-not (Test-Path -LiteralPath $image)) { throw 'Timed out waiting for the packaged-runtime screenshot.' }
    Start-Sleep -Seconds $RecordSeconds
}
finally {
    if (-not $process.HasExited -and $timer.Elapsed.TotalSeconds -ge $RecordSeconds) {
        [void]$process.CloseMainWindow()
        if (-not $process.WaitForExit(30000)) { $process.Kill($true); $process.WaitForExit() }
    } elseif (-not $process.HasExited) {
        $process.Kill($true)
        $process.WaitForExit()
    }
    $timer.Stop()
}

$runtimeLog = [IO.File]::ReadAllText($log)
if (-not $runtimeLog.Contains('Requested Goal 52 reference screenshot:')) { throw 'Packaged runtime did not log capture of the requested screenshot.' }
if (-not $runtimeLog.Contains("Camera preset applied: name='$Camera'")) { throw "Packaged runtime did not apply the requested camera '$Camera'." }
$cacheDirectory = Join-Path $projectSaved 'CollectedPSOs'
$recordings = @(Get-ChildItem -LiteralPath $cacheDirectory -File -Filter '*.rec.upipelinecache' -ErrorAction SilentlyContinue)
$copied = foreach ($record in $recordings) {
    $destination = Join-Path $out ("$Label-" + $record.Name)
    Copy-Item -LiteralPath $record.FullName -Destination $destination
    [ordered]@{ path = [IO.Path]::GetFileName($destination); size_bytes = (Get-Item -LiteralPath $destination).Length; sha256 = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash }
}
$runtimeLog = [IO.File]::ReadAllText($log)
$fps = @([regex]::Matches($runtimeLog, 'approximate_fps=([0-9.]+)') | ForEach-Object { [double]$_.Groups[1].Value })
$result = [ordered]@{
    label = $Label
    source_commit = (& git -C $repo rev-parse HEAD).Trim()
    runtime = 'packaged Win64 Development game'
    rhi = 'Launch default; record from packaged runtime log'
    camera = $Camera
    scenario = [IO.Path]::GetRelativePath($repo, $scenarioPath).Replace('\', '/')
    package_executable = [IO.Path]::GetRelativePath($repo, $game).Replace('\', '/')
    package_executable_sha256 = (Get-FileHash -LiteralPath $game -Algorithm SHA256).Hash
    started_utc = $startedUtc.ToString('o')
    launch_to_exit_seconds = [math]::Round($timer.Elapsed.TotalSeconds, 2)
    screenshot = [IO.Path]::GetRelativePath($repo, $image).Replace('\', '/')
    screenshot_sha256 = (Get-FileHash -LiteralPath $image -Algorithm SHA256).Hash
    runtime_log = [IO.Path]::GetRelativePath($repo, $log).Replace('\', '/')
    fps_samples_observed = $fps
    frames_over_500ms_samples = @([regex]::Matches($runtimeLog, 'frames_over_500ms=([0-9]+)') | ForEach-Object { [int]$_.Groups[1].Value })
    new_graphics_pso_misses = ([regex]::Matches($runtimeLog, 'Encountered a new graphics PSO:')).Count
    pso_recordings = @($copied)
}
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $index -Encoding utf8
$result | ConvertTo-Json -Depth 8
