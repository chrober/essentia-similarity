# Windows PowerShell 5.1 / PowerShell 7; private local offline benchmark.
[CmdletBinding()]
param(
    [string]$Repo = 'D:\LMS\essentia-similarity',
    [Parameter(Mandatory=$true)][string]$BlissDb,
    [Parameter(Mandatory=$true)][string]$FeatureDb,
    [Parameter(Mandatory=$true)][string]$PrivateOutputDir,
    [string]$EligibleManifest,
    [string]$Weights,
    [string]$GenreModelKey,
    [string]$MoodthemeModelKey,
    [int]$Seeds = 3,
    [int]$Seed = 20261210,
    [int]$TopK = 50,
    [int]$TimeoutSeconds = 180,
    [switch]$ExperimentalPreviewOptIn
)
$ErrorActionPreference = 'Stop'
$Branch = 'feat/research-real-library-engine-benchmark'
$Actual = & git -C $Repo branch --show-current
if ($LASTEXITCODE -ne 0 -or $Actual.Trim() -cne $Branch) {
    throw "Check out and update research branch $Branch first. No automatic checkout."
}
$OutDir = (Resolve-Path -LiteralPath $PrivateOutputDir).ProviderPath
if (!(Test-Path -LiteralPath $OutDir -PathType Container)) {
    throw 'Use an existing private local directory outside Git and synchronized folders.'
}
$Bliss = (Resolve-Path -LiteralPath $BlissDb).ProviderPath
$Features = (Resolve-Path -LiteralPath $FeatureDb).ProviderPath
$Python = (Get-Command python -ErrorAction Stop).Source
$Report = Join-Path $OutDir ('engine-benchmark-' + [guid]::NewGuid().ToString('N') + '.json')
$BuildDir = Join-Path $OutDir ('engine-build-' + [guid]::NewGuid().ToString('N'))
Write-Host '=== BUILD LOCAL RESEARCH RETRIEVAL BINARY (RELEASE) ==='
Push-Location $Repo
try {
    & cargo build --locked --release -p essentia-similarity-shadow --bin essentia-exact-retrieval --target-dir $BuildDir
    if ($LASTEXITCODE -ne 0) { throw 'Build failed; no benchmark executed.' }
} finally {
    Pop-Location
}
$Binary = Join-Path $BuildDir 'release\essentia-exact-retrieval.exe'
$Script = Join-Path $Repo 'scripts\benchmark_independent_engines.py'
$ArgsForPython = @($Script, '--bliss-db', $Bliss, '--feature-db', $Features,
    '--retrieval-binary', $Binary, '--output', $Report, '--seeds', "$Seeds",
    '--seed', "$Seed", '--top-k', "$TopK", '--timeout', "$TimeoutSeconds")
if ($EligibleManifest) { $ArgsForPython += @('--eligible-manifest', (Resolve-Path -LiteralPath $EligibleManifest).ProviderPath) }
if ($Weights) { $ArgsForPython += @('--weights', (Resolve-Path -LiteralPath $Weights).ProviderPath) }
if ($GenreModelKey) { $ArgsForPython += @('--genre-model-key', $GenreModelKey) }
if ($MoodthemeModelKey) { $ArgsForPython += @('--moodtheme-model-key', $MoodthemeModelKey) }
if ($ExperimentalPreviewOptIn) { $ArgsForPython += '--experimental-preview-opt-in' }
Write-Host '=== INDEPENDENT CANDIDATE RETRIEVAL (NO AUDIO ANALYSIS OR LIVE LMS) ==='
& $Python @ArgsForPython
if ($LASTEXITCODE -ne 0) { throw 'Benchmark refused or failed; no result claim made.' }
Write-Host '=== LOCAL AGGREGATE REPORT READY ==='
Write-Host 'Review before sharing. No song IDs, file paths or individual score/rank rows in report.'
