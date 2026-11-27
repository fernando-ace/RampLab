param(
    [string]$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "../..")).Path
)

$ErrorActionPreference = "Stop"
$assetRoot = Join-Path $ProjectRoot "tools/goal53/assets/polyhaven-tree-small-02"
$textureRoot = Join-Path $assetRoot "textures"
$metadataUrl = "https://api.polyhaven.com/files/tree_small_02"
$metadata = Invoke-RestMethod -Uri $metadataUrl
$gltf = $metadata.gltf.'2k'.gltf
if (-not $gltf -or -not $gltf.include) { throw "Poly Haven API did not return the expected glTF 2k manifest." }

New-Item -ItemType Directory -Force -Path $textureRoot | Out-Null
$downloads = @(@{ RelativePath = "tree_small_02_2k.gltf"; Record = $gltf })
foreach ($entry in $gltf.include.PSObject.Properties) {
    $downloads += @{ RelativePath = $entry.Name.Replace('/', '\'); Record = $entry.Value }
}

$records = @()
foreach ($item in $downloads) {
    $target = Join-Path $assetRoot $item.RelativePath
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    $temporary = "$target.download"
    Invoke-WebRequest -Uri $item.Record.url -OutFile $temporary
    $actualMd5 = (Get-FileHash -LiteralPath $temporary -Algorithm MD5).Hash.ToLowerInvariant()
    if ($actualMd5 -ne $item.Record.md5.ToLowerInvariant()) {
        Remove-Item -LiteralPath $temporary -Force
        throw "MD5 verification failed for $($item.RelativePath): expected $($item.Record.md5), got $actualMd5"
    }
    Move-Item -LiteralPath $temporary -Destination $target -Force
    $records += [ordered]@{
        path = $item.RelativePath.Replace('\', '/')
        url = $item.Record.url
        bytes = (Get-Item -LiteralPath $target).Length
        md5 = $actualMd5
        sha256 = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash
    }
}

# The model uses a separate leaf-alpha map distributed in Poly Haven's texture
# API. The API versioned image file provides the same content used by the build.
$textureApi = Invoke-RestMethod -Uri "https://api.polyhaven.com/files/tree_small_02"
$alphaRecord = $textureApi.leaves_alpha.'2k'.png
if (-not $alphaRecord) {
    throw "Could not resolve the leaf-alpha image through Poly Haven's public API."
}
$alphaPath = Join-Path $textureRoot "tree_small_02_leaves_alpha_2k.png"
$alphaTemp = "$alphaPath.download"
Invoke-WebRequest -Uri $alphaRecord.url -OutFile $alphaTemp
$alphaMd5 = (Get-FileHash -LiteralPath $alphaTemp -Algorithm MD5).Hash.ToLowerInvariant()
if ($alphaMd5 -ne $alphaRecord.md5.ToLowerInvariant()) {
    Remove-Item -LiteralPath $alphaTemp -Force
    throw "MD5 verification failed for tree_small_02_leaves_alpha_2k.png"
}
Move-Item -LiteralPath $alphaTemp -Destination $alphaPath -Force
$records += [ordered]@{
    path = "textures/tree_small_02_leaves_alpha_2k.png"
    url = $alphaRecord.url
    bytes = (Get-Item -LiteralPath $alphaPath).Length
    md5 = $alphaMd5
    sha256 = (Get-FileHash -LiteralPath $alphaPath -Algorithm SHA256).Hash
}

$manifest = [ordered]@{
    asset = "Tree Small 02"
    publisher = "Poly Haven"
    author = "Rico Cilliers"
    source_page = "https://polyhaven.com/a/tree_small_02"
    license = "CC0 1.0 Universal"
    license_url = "https://polyhaven.com/license"
    metadata_api = $metadataUrl
    acquisition = "Public CDN; no account, terms acceptance, or spend."
    downloaded_at_utc = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ssZ")
    files = $records
}
$manifestPath = Join-Path $assetRoot "acquisition-provenance.json"
$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding utf8
Write-Output "Verified $($records.Count) Poly Haven files; manifest: $manifestPath"
