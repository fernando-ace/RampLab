$ErrorActionPreference = 'Stop'
$target = Join-Path $PSScriptRoot 'baggage-tractor-train-lod0.glb'
$url = 'https://tevy.dev/models/baggage-tractor/v1/lod0.glb'
$expected = '15F59F862360E5E78DBC42F328DF1A519FB54453EA1238BC414F65FD3D6D607A'
$temporary = "$target.download"
try {
    Invoke-WebRequest -Uri $url -OutFile $temporary
    $actual = (Get-FileHash -LiteralPath $temporary -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw "Source hash mismatch: $actual" }
    Move-Item -LiteralPath $temporary -Destination $target -Force
    "Verified $target SHA256=$actual"
}
finally {
    Remove-Item -LiteralPath $temporary -Force -ErrorAction SilentlyContinue
}
