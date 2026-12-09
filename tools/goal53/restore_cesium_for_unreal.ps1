[CmdletBinding()]
param(
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$RepositoryRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
$ProjectDirectory = Join-Path $RepositoryRoot 'unreal\RampLabViewer'
$PluginDirectory = Join-Path $ProjectDirectory 'Plugins\CesiumForUnreal'
$PluginDescriptor = Join-Path $PluginDirectory 'CesiumForUnreal.uplugin'
$PinnedVersion = '2.29.1'
$EngineMajorMinor = '5.8'
$ReleaseAsset = 'https://github.com/CesiumGS/cesium-unreal/releases/download/v2.29.1/CesiumForUnreal-58-SourceOnly-v2.29.1.zip'
$ExpectedSha256 = '19d103edb08cd6abe0d729386ec4d085d07d415e1b8922133807de7c3240ab0e'

if (Test-Path -LiteralPath $PluginDescriptor -PathType Leaf) {
    $Installed = Get-Content -Raw -LiteralPath $PluginDescriptor | ConvertFrom-Json
    if ($Installed.VersionName -eq $PinnedVersion -and $Installed.EngineVersion -like "$EngineMajorMinor.*") {
        Write-Output "Cesium for Unreal $PinnedVersion for Unreal $EngineMajorMinor is already available at $PluginDirectory"
        exit 0
    }
    throw "A different Cesium plugin is already present at $PluginDirectory. It was left untouched; expected $PinnedVersion for Unreal $EngineMajorMinor."
}

if ($CheckOnly) {
    throw "Cesium for Unreal $PinnedVersion is not installed at $PluginDirectory. Rerun without -CheckOnly to restore the pinned public release."
}

if (Test-Path -LiteralPath $PluginDirectory) {
    throw "The plugin destination exists without its descriptor at $PluginDirectory. It was left untouched; inspect it before restoring."
}

$TemporaryRoot = Join-Path ([System.IO.Path]::GetTempPath()) "ramplab-cesium-$PinnedVersion-$([guid]::NewGuid().ToString('N'))"
$ArchivePath = Join-Path $TemporaryRoot 'CesiumForUnreal.zip'
$ExtractPath = Join-Path $TemporaryRoot 'extract'
$PluginParent = Split-Path -Parent $PluginDirectory
$StagingDirectory = Join-Path $PluginParent ".CesiumForUnreal.restore-$([guid]::NewGuid().ToString('N'))"

try {
    New-Item -ItemType Directory -Path $TemporaryRoot -Force | Out-Null
    Invoke-WebRequest -Uri $ReleaseAsset -OutFile $ArchivePath
    $ActualSha256 = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($ActualSha256 -ne $ExpectedSha256) {
        throw "Cesium release SHA-256 mismatch. Expected $ExpectedSha256, received $ActualSha256."
    }

    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractPath
    $Descriptor = Get-ChildItem -LiteralPath $ExtractPath -Filter 'CesiumForUnreal.uplugin' -File -Recurse | Select-Object -First 1
    if ($null -eq $Descriptor) {
        throw 'The verified Cesium archive did not contain CesiumForUnreal.uplugin.'
    }
    $Candidate = Get-Content -Raw -LiteralPath $Descriptor.FullName | ConvertFrom-Json
    if ($Candidate.VersionName -ne $PinnedVersion -or $Candidate.EngineVersion -notlike "$EngineMajorMinor.*") {
        throw "The verified release descriptor is not Cesium $PinnedVersion for Unreal $EngineMajorMinor."
    }

    New-Item -ItemType Directory -Path $PluginParent -Force | Out-Null
    New-Item -ItemType Directory -Path $StagingDirectory | Out-Null
    Copy-Item -Path (Join-Path $Descriptor.Directory.FullName '*') -Destination $StagingDirectory -Recurse
    if (!(Test-Path -LiteralPath (Join-Path $StagingDirectory 'CesiumForUnreal.uplugin') -PathType Leaf)) {
        throw 'The staged Cesium plugin descriptor is missing.'
    }
    Move-Item -LiteralPath $StagingDirectory -Destination $PluginDirectory
    Write-Output "Restored Cesium for Unreal $PinnedVersion for Unreal $EngineMajorMinor to $PluginDirectory"
}
finally {
    if (Test-Path -LiteralPath $TemporaryRoot) {
        $ResolvedTemporaryRoot = (Resolve-Path -LiteralPath $TemporaryRoot).Path
        $ResolvedSystemTemp = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath())
        if (!$ResolvedTemporaryRoot.StartsWith($ResolvedSystemTemp, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to clean temporary path outside the system temp directory: $ResolvedTemporaryRoot"
        }
        Remove-Item -LiteralPath $ResolvedTemporaryRoot -Recurse -Force
    }
    if (Test-Path -LiteralPath $StagingDirectory) {
        $ResolvedStagingDirectory = (Resolve-Path -LiteralPath $StagingDirectory).Path
        $ResolvedProjectDirectory = (Resolve-Path -LiteralPath $ProjectDirectory).Path
        if (!$ResolvedStagingDirectory.StartsWith($ResolvedProjectDirectory, [System.StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to clean staging path outside the project directory: $ResolvedStagingDirectory"
        }
        Remove-Item -LiteralPath $ResolvedStagingDirectory -Recurse -Force
    }
}
