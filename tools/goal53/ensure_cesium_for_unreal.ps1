param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
)

$ErrorActionPreference = 'Stop'
$VersionName = '2.29.1'
$EngineVersion = '5.8.0'
$PluginName = 'CesiumForUnreal'
$PluginDirectory = Join-Path $ProjectRoot "unreal\RampLabViewer\Plugins\$PluginName"
$Descriptor = Join-Path $PluginDirectory "$PluginName.uplugin"

function Test-PinnedPlugin([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $false }
    $Manifest = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json
    return $Manifest.VersionName -eq $VersionName -and $Manifest.EngineVersion -eq $EngineVersion
}

if (Test-PinnedPlugin $Descriptor) {
    Write-Output "GOAL53_CESIUM_READY version=$VersionName engine=$EngineVersion source=project-local"
    return
}

if (Test-Path -LiteralPath $PluginDirectory) {
    throw "CesiumForUnreal exists at '$PluginDirectory' but is not the pinned $VersionName / Unreal $EngineVersion build. It was preserved."
}

$ArchiveUrl = 'https://github.com/CesiumGS/cesium-unreal/releases/download/v2.29.1/CesiumForUnreal-58-v2.29.1.zip'
$TempRoot = Join-Path ([IO.Path]::GetTempPath()) ("goal53-cesium-" + [guid]::NewGuid().ToString('N'))
$ArchivePath = Join-Path $TempRoot 'cesium-for-unreal.zip'
$ExtractRoot = Join-Path $TempRoot 'extract'

try {
    $DriveRoot = [IO.Path]::GetPathRoot([IO.Path]::GetFullPath($ProjectRoot))
    $DriveInfo = [IO.DriveInfo]::new($DriveRoot)
    $RequiredFreeBytes = 6GB
    if ($DriveInfo.AvailableFreeSpace -lt $RequiredFreeBytes) {
        throw "Installing the pinned Cesium binary package needs at least 6 GB free on $DriveRoot. No project files were changed."
    }

    New-Item -ItemType Directory -Path $TempRoot -Force | Out-Null
    Write-Output "Downloading the public Cesium for Unreal $VersionName release for Unreal $EngineVersion."
    Invoke-WebRequest -Uri $ArchiveUrl -OutFile $ArchivePath
    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractRoot

    $PluginManifest = Get-ChildItem -LiteralPath $ExtractRoot -Filter "$PluginName.uplugin" -File -Recurse |
        Select-Object -First 1
    if (-not $PluginManifest -or -not (Test-PinnedPlugin $PluginManifest.FullName)) {
        throw "The downloaded archive did not contain the expected CesiumForUnreal $VersionName / Unreal $EngineVersion plugin."
    }

    $ExtractedPluginDirectory = $PluginManifest.Directory.FullName
    New-Item -ItemType Directory -Path (Split-Path -Parent $PluginDirectory) -Force | Out-Null
    Move-Item -LiteralPath $ExtractedPluginDirectory -Destination $PluginDirectory
    Write-Output "GOAL53_CESIUM_READY version=$VersionName engine=$EngineVersion source=public-github-release"
}
finally {
    if (Test-Path -LiteralPath $TempRoot) {
        Remove-Item -LiteralPath $TempRoot -Recurse -Force
    }
}
