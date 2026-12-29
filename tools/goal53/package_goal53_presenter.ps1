param(
    [Parameter(Mandatory = $true)][string]$ArchiveDirectory,
    [string]$CookDirectory = '.\artifacts\c53',
    [string]$EngineRoot = 'C:\Program Files\Epic Games\UE_5.8'
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
Push-Location $repo
try {
    $project = (Resolve-Path 'unreal/RampLabViewer/RampLabViewer.uproject').Path
    $archive = [IO.Path]::GetFullPath((Join-Path $repo $ArchiveDirectory))
    $cook = [IO.Path]::GetFullPath((Join-Path $repo $CookDirectory))
    New-Item -ItemType Directory -Force -Path (Join-Path $repo 'artifacts') | Out-Null
    $artifacts = (Resolve-Path 'artifacts').Path + [IO.Path]::DirectorySeparatorChar
    foreach ($path in @($archive, $cook)) {
        if (-not $path.StartsWith($artifacts, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Output directories must be inside the repository artifacts directory.'
        }
        if (Test-Path -LiteralPath $path) { throw "Output already exists: $path" }
    }
    $uat = Join-Path $EngineRoot 'Engine/Build/BatchFiles/RunUAT.bat'
    if (-not (Test-Path -LiteralPath $uat)) { throw 'Unreal AutomationTool was not found.' }
    # Cooking loads the editor module. Build it first so newly referenced
    # assets are discovered by the cooker after source changes.
    $build = Join-Path $EngineRoot 'Engine/Build/BatchFiles/Build.bat'
    & $build RampLabViewerEditor Win64 Development "-Project=$project" -WaitMutex -NoHotReload
    if ($LASTEXITCODE -ne 0) { throw "Editor build failed with exit code $LASTEXITCODE" }
    $platformCook = Join-Path $cook 'Windows'
    # Filesystem cooking avoids dependence on local Zen storage capacity.
    & $uat BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Shipping `
        -skipbuild -cook "-CookOutputDir=$platformCook" '-AdditionalCookerOptions=-SkipZenStore' `
        -utf8output -unattended
    if ($LASTEXITCODE -ne 0) { throw "Cook failed with exit code $LASTEXITCODE" }
    if (-not (Test-Path -LiteralPath (Join-Path $platformCook 'RampLabViewer/Metadata/packagestore.manifest'))) {
        throw 'Cook did not produce the expected package store manifest.'
    }
    & $uat BuildCookRun "-project=$project" -noP4 -platform=Win64 -clientconfig=Shipping `
        -build -skipcook -stage -pak -archive "-CookOutputDir=$cook" "-archivedirectory=$archive" `
        -utf8output -unattended
    if ($LASTEXITCODE -ne 0) { throw "Shipping build or stage failed with exit code $LASTEXITCODE" }
    $viewer = Join-Path $archive 'Windows/RampLabViewer.exe'
    if (-not (Test-Path -LiteralPath $viewer)) { throw 'Packaged viewer was not found.' }
    Write-Output "Packaged viewer: $viewer"
}
finally { Pop-Location }
