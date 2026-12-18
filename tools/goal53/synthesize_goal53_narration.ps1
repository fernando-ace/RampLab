param(
    [Parameter(Mandatory = $true)][string]$Schedule,
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [string]$Voice = 'Microsoft Zira Desktop'
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$entries = Get-Content -Raw -Encoding UTF8 -LiteralPath $Schedule | ConvertFrom-Json
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$speech = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $speech.SelectVoice($Voice)
    $speech.Rate = -1
    $speech.Volume = 90
    for ($index = 0; $index -lt $entries.Count; $index++) {
        $path = Join-Path $OutputDirectory ("{0:D2}.wav" -f $index)
        $speech.SetOutputToWaveFile($path)
        $speech.Speak([string]$entries[$index].text)
        $speech.SetOutputToNull()
    }
} finally {
    $speech.Dispose()
}
