$ErrorActionPreference = 'Stop'

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$ProjectDir = Join-Path $RepoRoot 'unreal/RampLabViewer'
$PluginDir = Join-Path $ProjectDir 'Plugins/CesiumForUnreal'
$PluginDescriptor = Join-Path $PluginDir 'CesiumForUnreal.uplugin'
$RequiredVersion = '2.29.1'
$RequiredEngine = '5.8.0'
$ArchiveUrl = 'https://github.com/CesiumGS/cesium-unreal/releases/download/v2.29.1/CesiumForUnreal-58-SourceOnly-v2.29.1.zip'
$ArchiveSha256 = '19d103edb08cd6abe0d729386ec4d085d07d415e1b8922133807de7c3240ab0e'

function Assert-CompatiblePlugin([string]$DescriptorPath) {
    if (-not (Test-Path -LiteralPath $DescriptorPath -PathType Leaf)) {
        throw "Cesium plugin descriptor not found: $DescriptorPath"
    }
    $Descriptor = Get-Content -LiteralPath $DescriptorPath -Raw | ConvertFrom-Json
    if ($Descriptor.VersionName -ne $RequiredVersion -or $Descriptor.EngineVersion -ne $RequiredEngine) {
        throw "Cesium plugin mismatch at '$DescriptorPath': found $($Descriptor.VersionName) for Engine $($Descriptor.EngineVersion); required $RequiredVersion for Engine $RequiredEngine. No files were overwritten."
    }
}

if (Test-Path -LiteralPath $PluginDir) {
    Assert-CompatiblePlugin $PluginDescriptor
    Write-Output "Cesium for Unreal $RequiredVersion for Unreal Engine $RequiredEngine is already available at $PluginDir."
    exit 0
}

$PluginParent = Split-Path -Parent $PluginDir
New-Item -ItemType Directory -Path $PluginParent -Force | Out-Null
$TempRoot = Join-Path ([IO.Path]::GetTempPath()) ("ramplab-cesium-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $TempRoot | Out-Null
try {
    $ArchivePath = Join-Path $TempRoot 'CesiumForUnreal.zip'
    $ExtractPath = Join-Path $TempRoot 'extract'
    Invoke-WebRequest -Uri $ArchiveUrl -OutFile $ArchivePath
    $ActualSha256 = (Get-FileHash -LiteralPath $ArchivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($ActualSha256 -ne $ArchiveSha256) {
        throw "Cesium archive SHA-256 mismatch: expected $ArchiveSha256, received $ActualSha256."
    }

    Expand-Archive -LiteralPath $ArchivePath -DestinationPath $ExtractPath
    $Descriptors = @(Get-ChildItem -LiteralPath $ExtractPath -Filter 'CesiumForUnreal.uplugin' -File -Recurse)
    if ($Descriptors.Count -ne 1) {
        throw "Expected one CesiumForUnreal.uplugin in the verified archive; found $($Descriptors.Count)."
    }
    Assert-CompatiblePlugin $Descriptors[0].FullName
    Copy-Item -LiteralPath $Descriptors[0].Directory.FullName -Destination $PluginDir -Recurse
    Assert-CompatiblePlugin $PluginDescriptor
    Write-Output "Restored Cesium for Unreal $RequiredVersion for Unreal Engine $RequiredEngine to the project-local Plugins folder. UnrealBuildTool will compile the source-only plugin with the project."
}
finally {
    $TempRootResolved = [IO.Path]::GetFullPath($TempRoot)
    $SystemTempResolved = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
    if (-not $TempRootResolved.StartsWith($SystemTempResolved, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to remove a temporary path outside the system temp directory: $TempRootResolved"
    }
    if (Test-Path -LiteralPath $TempRootResolved) {
        Remove-Item -LiteralPath $TempRootResolved -Recurse -Force
    }
}
