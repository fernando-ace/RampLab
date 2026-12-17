param(
    [string]$Executable = '.\artifacts\goal53-mowing-subtle-v287\Windows\RampLabViewer.exe',
    [ValidateRange(30, 300)]
    [int]$TimeoutSeconds = 90
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Push-Location $root
try {
    $launcher = (Resolve-Path -LiteralPath $Executable).Path
    $binary = Join-Path (Split-Path $launcher -Parent) 'RampLabViewer\Binaries\Win64\RampLabViewer.exe'
    if (-not (Test-Path -LiteralPath $binary -PathType Leaf)) { throw 'Packaged game binary is missing.' }
    $directory = Join-Path $root 'artifacts\goal53-control-check'
    New-Item -ItemType Directory -Path $directory -Force | Out-Null
    $id = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
    $log = Join-Path $directory "$id.runtime.log"
    $arguments = @('-windowed', '-ResX=1280', '-ResY=800', '-NoSplash', '-RampLabControlCheck',
        '-DisablePlugins=UdpMessaging,TcpMessaging',
        '-UDPMESSAGING_TRANSPORT_ENABLE=0', "-abslog=`"$log`"")
    $process = Start-Process -FilePath $binary -ArgumentList $arguments -WorkingDirectory (Split-Path $binary -Parent) -PassThru
    try {
        if (-not $process.WaitForExit($TimeoutSeconds * 1000)) { throw 'Packaged control check timed out.' }
        if (-not (Test-Path -LiteralPath $log)) { throw 'Packaged control check produced no log.' }
        $result = Select-String -LiteralPath $log -Pattern 'RampLab control check: (PASSED|FAILED)' | Select-Object -Last 1
        if (-not $result -or $result.Line -notmatch 'control check: PASSED') { throw "Packaged control check failed. Log: $log" }
        $assessment = [pscustomobject]@{
            status = 'Packaged subsystem control check passed'
            package = $launcher
            binary_sha256 = (Get-FileHash -LiteralPath $binary -Algorithm SHA256).Hash
            runtime_log = $log
            runtime_log_sha256 = (Get-FileHash -LiteralPath $log -Algorithm SHA256).Hash
            observed_result = $result.Line
            ui_clicks_tested = $false
            exit_code = $process.ExitCode
        }
        $assessment | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $directory "$id.json") -Encoding UTF8
        $assessment
    }
    finally {
        if (-not $process.HasExited) { & taskkill.exe /PID $process.Id /T /F | Out-Null }
    }
}
finally { Pop-Location }
