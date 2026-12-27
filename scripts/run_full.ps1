# Reproduce PCB on Windows with the reference environment.
param(
    [string]$Python = "python",
    [string]$Root = (Split-Path -Parent $PSScriptRoot)
)
$ErrorActionPreference = "Stop"
$env:PYTHONPATH = $Root
$env:PYTHONWARNINGS = "ignore"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:NUMEXPR_NUM_THREADS = "1"
$env:VECLIB_MAXIMUM_THREADS = "1"
$env:PCB_TORCH_THREADS = "1"
$env:PCB_RUNTIME_LABEL = "Windows 11, Intel Core i7-12700H, Python 3.12.7, torch 2.6.0+cu126 (CPU)"
Set-Location -LiteralPath $Root

# Build hashed source manifest over the official clean test split.
& $Python -m pcb manifest --root $Root
if ($LASTEXITCODE -ne 0) { throw "manifest step failed" }

# Trackers run in isolated per-tracker process pools.  This bounds memory use
# (the Rust Nebula DLL has its own internal pool; Torch/Astra has a large
# process footprint) and makes each cell resumable from disk.
$plan = @(
    @{ Tracker = "fcpe";   Workers = 1 },   # CUDA GPU (FP32), one worker
    @{ Tracker = "rmvpe";  Workers = 2 },   # CUDA GPU (FP32), official checkpoint
    @{ Tracker = "torchcrepe"; Workers = 2 }, # CUDA GPU (FP32), full-capacity CREPE
    @{ Tracker = "dio";    Workers = 6 },   # WORLD DIO + StoneMask, CPU
    @{ Tracker = "harvest"; Workers = 16 }, # WORLD Harvest, CPU
    @{ Tracker = "swift";  Workers = 2 },   # ONNX Runtime CPU, one ONNX thread
    @{ Tracker = "nebula"; Workers = 6 },
    @{ Tracker = "swipe";  Workers = 2 },
    @{ Tracker = "astra";  Workers = 3 },
    @{ Tracker = "praat";  Workers = 2 },
    @{ Tracker = "rapt";   Workers = 2 },
    @{ Tracker = "shs";    Workers = 2 }
)
foreach ($job in $plan) {
    $tracker = $job.Tracker; $workers = $job.Workers
    Write-Host "=== running $tracker ($workers workers) ==="
    & $Python -u -m pcb run --root $Root --trackers $tracker --workers $workers *> "$Root\results\run_${tracker}_reproduce.log"
    if ($LASTEXITCODE -ne 0) { throw "tracker $tracker failed; inspect results\run_${tracker}_reproduce.log" }
}

& $Python -m pcb score --root $Root
if ($LASTEXITCODE -ne 0) { throw "scoring failed" }
& $Python -m pcb report --root $Root
if ($LASTEXITCODE -ne 0) { throw "report generation failed" }
& $Python -m pcb.readme --root $Root
if ($LASTEXITCODE -ne 0) { throw "README generation failed" }
& $Python -m pytest -q "$Root\tests"
