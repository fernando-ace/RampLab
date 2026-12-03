param(
    [Parameter(Mandatory = $true)][string]$ArchiveDirectory,
    [Parameter(Mandatory = $true)][string]$BuildLog
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$source = Join-Path $repo 'unreal/RampLabViewer/Source/RampLabIntegration/Private/RampLabWorldActor.cpp'
$backup = "$source.goal53-backup"
$project = Join-Path $repo 'unreal/RampLabViewer/RampLabViewer.uproject'
$uat = 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\RunUAT.bat'
$archive = [IO.Path]::GetFullPath((Join-Path $repo $ArchiveDirectory))
$log = [IO.Path]::GetFullPath((Join-Path $repo $BuildLog))

if (-not (Test-Path -LiteralPath $uat)) { throw "Unreal Automation Tool not found: $uat" }
$original = [IO.File]::ReadAllBytes($source)
$before = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
[IO.File]::WriteAllBytes($backup, $original)
try {
    $text = [IO.File]::ReadAllText($source)
    $local = 'CameraFocus = ToWorld({-180.0, 250.0}, 100.0f); CameraDistance = 72000.0f; CameraYaw = -28.0f; CameraPitch = -24.0f;'
    $baseline = 'CameraFocus = ToWorld({0.0, 220.0}, 0.0f); CameraDistance = 102000.0f; CameraYaw = -36.0f; CameraPitch = -47.0f;'
    if (-not $text.Contains($local)) { throw 'Expected pre-existing local Overview camera edit was not found exactly.' }
    $text = $text.Replace($local, $baseline)
    [IO.File]::WriteAllText($source, $text, [Text.UTF8Encoding]::new($false))

    New-Item -ItemType Directory -Force -Path (Split-Path $archive) | Out-Null
    New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
    & $uat BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$archive" -utf8output *> $log
    if ($LASTEXITCODE -ne 0) { throw "BuildCookRun failed with exit code $LASTEXITCODE; inspect $log" }
    Select-String -LiteralPath $log -Pattern 'BUILD SUCCESSFUL|AutomationTool exiting|PackagingResults:' |
        ForEach-Object { $_.Line }
}
finally {
    [IO.File]::WriteAllBytes($source, $original)
    $after = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue
    if ($after -ne $before) { throw "Protected Overview camera source restoration failed: $before -> $after" }
    "PROTECTED_OVERVIEW_CAMERA_RESTORED_SHA256=$after"
}
