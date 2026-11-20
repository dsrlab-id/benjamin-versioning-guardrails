param(
    [string[]]$Models = @("qwen3.8:27b-q8_0", "qwen3:8b", "gemma3:27b", "mistral-small3.2:24b"),
    [string]$DeclaredHost = "local-ollama-workstation",
    [switch]$AllowDirty,
    [switch]$SkipMechanism,
    [switch]$SkipAnalyze,
    [switch]$PaperPerf,
    [switch]$FullPerf
)

$ErrorActionPreference = "Stop"
$Py = ".\.venv\Scripts\python.exe"

# Discover installed Ollama models
try {
    $tags = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 5
    $installed = @($tags.models | ForEach-Object { $_.name })
    Write-Host "Ollama aktif. Model terpasang:" ($installed -join ", ")
} catch {
    Write-Error "Ollama tidak terjangkau di http://localhost:11434/api/tags. Jalankan 'ollama serve' terlebih dahulu."
    exit 1
}

$SelectedModels = @($Models | Where-Object { $installed -contains $_ })
if ($SelectedModels.Count -eq 0) {
    Write-Host "Tidak ada model dari daftar default yang cocok; memakai semua model terpasang (maks 4):"
    $SelectedModels = @($installed | Select-Object -First 4)
}

$DirtyArg = @()
if ($AllowDirty) { $DirtyArg = @("--allow-dirty") }

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"

foreach ($model in $SelectedModels) {
    $slug = ($model -replace '[:/\\ ]', '_')
    $heldoutOut = ".runs\phase6-live-heldout-$slug-$stamp"
    $advOut     = ".runs\phase6-live-adversarial-$slug-$stamp"

    Write-Host "`n=== [E3/E4] Heldout 12 kasus | Model: $model ==="
    & $Py examples/phase55/live_27b_suite.py `
        --output $heldoutOut `
        --cases-file examples/phase55/eval/phase6-heldout-cases.json `
        --model $model `
        --reviewer blind `
        --max-total-calls 90 `
        --declared-host $DeclaredHost `
        --freeze-file examples/phase55/eval/freeze.json `
        @DirtyArg `
        --authorize-live
    if ($LASTEXITCODE -ne 0) { Write-Host "Catatan: exit code $LASTEXITCODE (wajar jika overall_pass_rate < 1.0); lanjut ke suite berikutnya." }

    Write-Host "`n=== [E3/E4] Adversarial 12 kasus | Model: $model ==="
    & $Py examples/phase55/live_27b_suite.py `
        --output $advOut `
        --cases-file examples/phase55/eval/phase6-adversarial-cases.json `
        --model $model `
        --reviewer blind `
        --max-total-calls 60 `
        --declared-host $DeclaredHost `
        --freeze-file examples/phase55/eval/freeze.json `
        @DirtyArg `
        --authorize-live
    if ($LASTEXITCODE -ne 0) { Write-Host "Catatan: exit code $LASTEXITCODE (wajar jika overall_pass_rate < 1.0); lanjut ke suite berikutnya." }
}

if (-not $SkipMechanism) {
    Write-Host "`n=== [E1b] Re-run mechanism + replay semua proposal B live terbaru ==="
    & $Py examples/phase6/run_mechanism.py --manifest examples/phase6/manifest.json --output ".runs\phase6-mechanism-$stamp" @DirtyArg
}

if ($PaperPerf) {
    Write-Host "`n=== [E2] Benchmark performa real-clock profil PAPER (10 warmup, 120 req x 5 repeat) ==="
    & $Py examples/phase6/run_perf.py --profile paper --output ".runs\phase6-perf-paper-$stamp" @DirtyArg
}

if ($FullPerf) {
    Write-Host "`n=== [E2] Benchmark performa real-clock profil FULL (50 warmup, 1000 req x 5 repeat) ==="
    & $Py examples/phase6/run_perf.py --profile full --output ".runs\phase6-perf-full-$stamp" @DirtyArg
}

if (-not $SkipAnalyze) {
    Write-Host "`n=== Regenerasi Paket Data Paper (T1-T11, A1, F1-F3) ==="
    & $Py examples/phase6/analyze.py --runs-dir .runs --paper-dir examples/phase6/paper
    Write-Host "Selesai. Hasil paper berada di examples/phase6/paper/"
}
