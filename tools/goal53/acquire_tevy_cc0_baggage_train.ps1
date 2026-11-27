[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$assetDir = Join-Path $root 'tools\goal53\assets\tevy-cc0-baggage-train-v1'
$files = @(
    @{ Name = 'lod0.glb'; Url = 'https://tevy.dev/models/baggage-tractor/v1/lod0.glb'; Sha256 = '15F59F862360E5E78DBC42F328DF1A519FB54453EA1238BC414F65FD3D6D607A' },
    @{ Name = 'lod1.glb'; Url = 'https://tevy.dev/models/baggage-tractor/v1/lod1.glb'; Sha256 = 'C0A16046EFFC860CCF352481CCC8F182A4EBAD8A6C840965D19F11D66B14132F' },
    @{ Name = 'lod2.glb'; Url = 'https://tevy.dev/models/baggage-tractor/v1/lod2.glb'; Sha256 = '693B92D1D97EAF9938E0172B0669D9A106E0796065D3F66466872293131ED101' }
)
New-Item -ItemType Directory -Force -Path $assetDir | Out-Null
foreach ($file in $files) {
    $target = Join-Path $assetDir $file.Name
    if (Test-Path -LiteralPath $target) {
        $current = (Get-FileHash -Algorithm SHA256 -LiteralPath $target).Hash
        if ($current -eq $file.Sha256) { Write-Output "VERIFIED $($file.Name) $current"; continue }
    }
    $temporary = "$target.download"
    try {
        Invoke-WebRequest -Uri $file.Url -OutFile $temporary -UseBasicParsing
        $downloadHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $temporary).Hash
        if ($downloadHash -ne $file.Sha256) { throw "SHA-256 mismatch for $($file.Name): $downloadHash" }
        Move-Item -LiteralPath $temporary -Destination $target -Force
        Write-Output "DOWNLOADED $($file.Name) $downloadHash"
    } finally {
        if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
    }
}
