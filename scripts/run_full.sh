#!/usr/bin/env bash
# Reproduce PCB on a POSIX machine with the same third-party trackers.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-python}"
export PYTHONPATH="$ROOT"
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PCB_TORCH_THREADS=1
cd "$ROOT"
"$PY" -m pcb manifest --root "$ROOT"

# Isolated per-tracker pools bound memory use; completed cells resume from cache.
run_one() {
  local tracker="$1" workers="$2"
  echo "=== running $tracker ($workers workers) ==="
  "$PY" -u -m pcb run --root "$ROOT" --trackers "$tracker" --workers "$workers" \
    > "results/run_${tracker}_reproduce.log" 2>&1
}
run_one fcpe 1      # CUDA GPU (FP32), one worker
run_one rmvpe 2     # CUDA GPU (FP32), official RMVPE checkpoint
run_one torchcrepe 2 # CUDA GPU (FP32), full-capacity TorchCREPE
run_one dio 6       # WORLD DIO + StoneMask, CPU
run_one harvest 16  # WORLD Harvest, CPU
run_one swift 2     # ONNX Runtime CPU, one ONNX thread
run_one nebula 6
run_one swipe 2
run_one astra 3
run_one praat 2
run_one rapt 2
run_one shs 2

"$PY" -m pcb score --root "$ROOT"
"$PY" -m pcb report --root "$ROOT"
"$PY" -m pcb.readme --root "$ROOT"
"$PY" -m pytest -q "$ROOT/tests"
