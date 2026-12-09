param(
    [Parameter(Mandatory = $true)][string]$CollectedDirectory,
    [Parameter(Mandatory = $true)][string]$Prefix
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$project = Join-Path $repo 'unreal/RampLabViewer/RampLabViewer.uproject'
$engineRoot = 'C:\Program Files\Epic Games\UE_5.8'
$commandlet = Join-Path $engineRoot 'Engine/Binaries/Win64/UnrealEditor-Cmd.exe'
$inputDirectory = (Resolve-Path (Join-Path $repo $CollectedDirectory)).Path
$metadata = Join-Path $repo 'unreal/RampLabViewer/Saved/Cooked/Windows/RampLabViewer/Metadata/PipelineCaches'
$destinationDirectory = Join-Path $repo 'unreal/RampLabViewer/Build/Windows/PipelineCaches'
$destination = Join-Path $destinationDirectory "${Prefix}_RampLabViewer_PCD3D_SM5.spc"
$log = Join-Path $inputDirectory "${Prefix}-expand.log"

if ($Prefix -notmatch '^[A-Za-z0-9_-]+$') { throw 'Prefix may contain only letters, digits, hyphens, and underscores.' }
if (-not (Test-Path -LiteralPath $commandlet)) { throw "Unreal Engine commandlet not found: $commandlet" }
if (-not (Test-Path -LiteralPath $metadata)) { throw "Cooked shader pipeline metadata is missing: $metadata. Package after enabling Windows stable shader keys first." }
$recordings = @(Get-ChildItem -LiteralPath $inputDirectory -File -Filter '*.rec.upipelinecache')
$keys = @(Get-ChildItem -LiteralPath $metadata -File -Filter '*.shk')
if ($recordings.Count -eq 0) { throw "No recorded PSO caches found in $inputDirectory" }
if ($keys.Count -eq 0) { throw "No stable shader key files found in $metadata" }
New-Item -ItemType Directory -Force -Path $destinationDirectory | Out-Null
if (Test-Path -LiteralPath $destination) { throw "Refusing to overwrite existing stable cache: $destination" }

$psi = [Diagnostics.ProcessStartInfo]::new()
$psi.FileName = $commandlet
$psi.WorkingDirectory = $engineRoot
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
foreach ($arg in @(
    $project,
    '-run=ShaderPipelineCacheTools', 'expand',
    (Join-Path $inputDirectory '*.rec.upipelinecache'),
    (Join-Path $metadata '*.shk'),
    $destination,
    '-unattended', '-nop4'
)) { [void]$psi.ArgumentList.Add($arg) }
$process = [Diagnostics.Process]::Start($psi)
$stdoutTask = $process.StandardOutput.ReadToEndAsync()
$stderrTask = $process.StandardError.ReadToEndAsync()
$process.WaitForExit()
$combined = $stdoutTask.Result + [Environment]::NewLine + $stderrTask.Result
[IO.File]::WriteAllText($log, $combined)
if ($process.ExitCode -ne 0) { throw "ShaderPipelineCacheTools failed ($($process.ExitCode)); inspect $log" }
if (-not (Test-Path -LiteralPath $destination)) { throw "Expansion did not produce $destination; inspect $log" }
$match = [regex]::Match($combined, 'Wrote\s+(\d+)\s+binary PSOs\s+\(graphics:\s*(\d+)')
if (-not $match.Success -or [int]$match.Groups[2].Value -eq 0) {
    throw "Expansion did not report any usable graphics PSOs; inspect $log"
}
$result = [ordered]@{
    output = [IO.Path]::GetRelativePath($repo, $destination).Replace('\', '/')
    output_sha256 = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    output_size_bytes = (Get-Item -LiteralPath $destination).Length
    stable_shader_key_files = @($keys | ForEach-Object { [IO.Path]::GetRelativePath($repo, $_.FullName).Replace('\', '/') })
    recorded_cache_files = @($recordings | ForEach-Object { [IO.Path]::GetRelativePath($repo, $_.FullName).Replace('\', '/') })
    binary_pso_count = [int]$match.Groups[1].Value
    graphics_pso_count = [int]$match.Groups[2].Value
    commandlet_log = [IO.Path]::GetRelativePath($repo, $log).Replace('\', '/')
}
$result | ConvertTo-Json -Depth 6
