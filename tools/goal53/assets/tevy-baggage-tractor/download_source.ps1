$ErrorActionPreference = 'Stop'
for ($lod = 0; $lod -le 2; $lod++) {
    $target = Join-Path $PSScriptRoot "baggage-tractor-train-lod$lod.glb"
    $url = "https://tevy.dev/models/baggage-tractor/v1/lod$lod.glb"
    $expected = @(
        '15F59F862360E5E78DBC42F328DF1A519FB54453EA1238BC414F65FD3D6D607A',
        'C0A16046EFFC860CCF352481CCC8F182A4EBAD8A6C840965D19F11D66B14132F',
        '693B92D1D97EAF9938E0172B0669D9A106E0796065D3F66466872293131ED101'
    )[$lod]
    $temporary = "$target.download"
    try {
        Invoke-WebRequest -Uri $url -OutFile $temporary
        $actual = (Get-FileHash -LiteralPath $temporary -Algorithm SHA256).Hash
        if ($actual -ne $expected) { throw "Source hash mismatch for LOD$lod`: $actual" }
        Move-Item -LiteralPath $temporary -Destination $target -Force
        "Verified $target SHA256=$actual"
    }
    finally {
        Remove-Item -LiteralPath $temporary -Force -ErrorAction SilentlyContinue
    }
}
