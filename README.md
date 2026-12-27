# Pitch Consistency Benchmark (PCB)

**Version 1.3.0** · annotation-free · metamorphic / equivariance & robustness evaluation for monophonic F0 trackers

PCB asks a different question from accuracy benchmarks: **does a tracker's own clean F0 output change according to physics when the audio is transformed in a way with a known F0 action, and does it stay stable under noise and accompaniment?** No reference pitch labels are used for scoring. It reuses the clean test split of [lars76/pitch-benchmark v2.1](https://github.com/lars76/pitch-benchmark): **10 corpora, 251 clips, 27.3 minutes, 16 kHz mono**.

**Full report:** [`reports/REPORT.md`](reports/REPORT.md) · **web version:** [`reports/report.html`](reports/report.html) · **protocol:** [`METHODOLOGY.md`](METHODOLOGY.md) · **raw summary:** [`results/summary.json`](results/summary.json)

## Results at a glance

| Tracker | **PCB Score ↑ [95% CI]** | GEI ↑ [95% CI] | ISI ↑ [95% CI] | Rate avg ↑ | Reversal ↑ | Noise avg ↑ | Competing speech ↑ | Music accomp. ↑ | Clean voiced coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **AstraF0** | **91.93 [91.53, 92.28]** | 96.50 [96.06, 96.86] | 87.36 [86.78, 87.94] | 97.7 | 94.7 | 95.1 | 73.6 | 85.6 | 60.7% |
| **RMVPE (CUDA GPU)** | **90.46 [89.91, 90.94]** | 95.88 [95.43, 96.25] | 85.05 [84.28, 85.75] | 96.5 | 95.2 | 92.8 | 73.2 | 81.4 | 56.9% |
| **SwiftF0** | **89.71 [89.25, 90.14]** | 97.09 [96.79, 97.33] | 82.34 [81.57, 83.07] | 96.9 | 99.1 | 92.2 | 84.3 | 60.7 | 57.6% |
| **FCPE (CUDA GPU)** | **87.56 [86.76, 88.21]** | 96.02 [95.53, 96.43] | 79.10 [77.87, 80.11] | 96.4 | 96.3 | 88.9 | 74.4 | 64.3 | 56.3% |
| **Nebula (Rust AVX)** | **80.54 [79.58, 81.52]** | 93.98 [93.04, 94.84] | 67.11 [65.88, 68.39] | 93.6 | 97.4 | 70.3 | 68.5 | 59.3 | 64.7% |
| **Praat** | **78.83 [78.29, 79.22]** | 96.35 [96.02, 96.60] | 61.31 [60.44, 61.98] | 96.0 | 99.1 | 61.6 | 70.3 | 51.8 | 59.3% |
| **SHS** | **77.62 [76.68, 78.33]** | 90.49 [89.51, 91.25] | 64.75 [63.70, 65.60] | 90.0 | 97.7 | 62.2 | 73.7 | 61.0 | 63.0% |
| **RAPT** | **74.14 [73.37, 74.80]** | 89.02 [88.10, 89.79] | 59.27 [58.38, 60.06] | 89.3 | 89.4 | 57.3 | 69.8 | 52.6 | 59.0% |
| **Harvest** | **71.60 [70.71, 72.44]** | 85.85 [85.04, 86.63] | 57.35 [56.21, 58.44] | 85.4 | 88.7 | 57.1 | 64.6 | 50.6 | 75.4% |
| **SWIPE** | **70.85 [69.89, 71.72]** | 85.02 [84.00, 85.95] | 56.68 [55.54, 57.68] | 84.9 | 90.1 | 50.6 | 66.7 | 58.9 | 64.8% |
| **TorchCREPE (CUDA GPU)** | **69.57 [65.90, 72.23]** | 80.57 [76.43, 85.83] | 58.58 [54.41, 60.69] | 82.5 | 78.7 | 53.2 | 67.3 | 60.7 | 42.9% |
| **DIO** | **68.81 [67.91, 69.69]** | 87.07 [86.28, 87.85] | 50.55 [49.18, 51.88] | 86.1 | 94.5 | 45.0 | 61.9 | 50.3 | 57.7% |

*All numbers are percentages of clean-baseline voiced frames that remain consistently tracked (higher is better). Brackets are paired clip-cluster bootstrap 95% confidence intervals (20,000 draws). **PCB Score = 0.5·GEI + 0.5·ISI.** GEI: mean end-to-end consistency @50 cents (E2E@50) over nine geometric probes; ISI: mean E2E@50 over 20 additive-interference cells (4 types × 5 TBR levels). Clean voiced coverage is an activity diagnostic only and is not part of the score.*

### What is measured

| Probe family | Conditions | Expected relation on the clean output $f_x(t)$ |
|---|---|---|
| **Direct playback-rate resampling** (pitch + tempo together, no WSOLA/phase vocoder) | −4, −2, −1, +1, +2, +4 semitones | $f_{R_r x}(t/r)=r\,f_x(t)$; duration ×$1/r$, F0 ×$r$ |
| **Time reversal** | full-clip exact reversal | $f_{Jx}(t)=f_x(T_{\mathrm{rev}}-t)$; voicing mirrored |
| **Reversal × rate** | −2, +2 semitones on reversed audio | both relations composed |
| **White / pink noise** | +20, +10, +5, 0, −5 dB TBR | target F0 unchanged; stability vs own clean output |
| **Competing speech** | same TBR levels | real speech donor from a different official speech corpus |
| **Instrumental accompaniment** | same TBR levels | RMS-equal two-instrument bed from Bach10Synth + URMP |

**Primary endpoint E2E@50:** fraction of clean-baseline voiced frames (inside the shared 32.7–1200 Hz domain) for which the probe output is also voiced and lies within 50 cents of the analytically transported baseline. A voiced dropout counts as failure. The headline therefore penalises pitch drift, octave changes and voicing dropouts together. The full report also lists conditional pitch agreement among jointly voiced frames, voiced and unvoiced retention, residual quantiles, octave-inconsistency rates and every per-condition table.

### Key findings

- **Overall consistency ranking (PCB Score):** AstraF0 (91.93%) > RMVPE (CUDA GPU) (90.46%) > SwiftF0 (89.71%) > FCPE (CUDA GPU) (87.56%) > Nebula (Rust AVX) (80.54%) > Praat (78.83%) > SHS (77.62%) > RAPT (74.14%) > Harvest (71.60%) > SWIPE (70.85%) > TorchCREPE (CUDA GPU) (69.57%) > DIO (68.81%).
- **Paired bootstrap significance:** 60 of 66 pairwise PCB comparisons are significant after max-|t| multiple-comparison correction; full simultaneous intervals are in the report and `results/tables/pairwise.csv`.
- **Geometric equivariance:** highest SwiftF0 (97.1% E2E@50); lowest TorchCREPE (CUDA GPU) (80.6%).
- **Time-reversal equivariance:** highest SwiftF0 (99.1% E2E@50); lowest TorchCREPE (CUDA GPU) (78.7%).
- **Noise stability:** highest AstraF0 (95.1% E2E@50); lowest DIO (45.0%).
- **Competing-speech stability:** highest SwiftF0 (84.3% E2E@50); lowest DIO (61.9%).
- **Instrumental-accompaniment stability:** highest AstraF0 (85.6% E2E@50); lowest DIO (50.3%).
- **Interference stability:** highest AstraF0 (87.4% E2E@50); lowest DIO (50.5%).

> **Interpretation.** Consistency is not accuracy. A stably wrong tracker (for example constant-pitch or all-unvoiced) can appear consistent; clean voiced coverage and degenerate-output guards are therefore reported. Interference probes use each tracker's own clean output as the reference; low TBR makes the target non-dominant or inaudible, so inspect the per-type/per-level curves rather than only ISI. Direct resampling couples pitch, tempo, formants and vibrato (tape/chipmunk effect), and reversal is non-natural; both are deliberate analytic stress probes. PCB complements—not replaces—an annotated accuracy benchmark.

## Dataset and design at a glance

| Corpus | Test clips | Audio (s) | Mean clip (s) |
|---|---:|---:|---:|
| APLAWD | 16 | 13.6 | 0.85 |
| AVID | 26 | 257.7 | 9.91 |
| Bach10Synth | 23 | 211.8 | 9.21 |
| FDA | 40 | 130.8 | 3.27 |
| KEELE | 20 | 193.2 | 9.66 |
| OSFGlottis | 25 | 250.0 | 10.00 |
| SVD | 26 | 50.0 | 1.92 |
| SpeechSynth | 26 | 50.3 | 1.93 |
| URMP | 25 | 247.0 | 9.88 |
| Vocadito | 24 | 233.9 | 9.74 |

- **Source:** `test/audio/identity` (clean) of pitch-benchmark v2.1 snapshot `9d6bab2`; manifest digest `9291909b5586f2f580835009aa671e9ecec2f5eee93efc613cd042cad945e361`. Audio is **not redistributed**; `data/source_manifest.json` stores paths, sizes, durations and SHA-256 hashes. Original dataset license: CC BY-NC-SA 4.0, research use only.
- **Scored probes:** 29 per tracker = 9 geometric + 20 interference. Clean identity control (E(x) vs E(x)) is a pipeline sanity cell and is not scored.
- **Statistics:** paired clip-cluster bootstrap over source clips within each corpus (20,000 replicates, common random numbers across trackers/conditions); pairwise single-step max-|t| dominance at family-wise α = 0.05. CIs apply to the fixed ten corpora and their clips.
- **Determinism:** all noise seeds, donor choices/crops and rational rate factors are deterministic; data, design, package versions and artefact SHA-256 are recorded in `data/`, `environment.json`.

## Evaluated trackers

| Tracker | Family | Release / source | Fixed operating point |
|---|---|---|---|
| AstraF0 | neural | KdaiP/AstraF0 main f1b4d62 | provider default threshold 0.06 (>), period_weight=0.0; confidence linearly aligned to 16 ms |
| RMVPE (CUDA GPU) | neural | lj1995 RMVPE rmvpe.pt (SHA-256 6d62215f...c4ec193) | official pitch-benchmark v2.1 RMVPE adapter: E2E0 DeepU-Net+BiGRU, 10 ms native frames, band mask 32.7-1200 Hz, local weighted-average cents decoder, official default aligned-periodicity threshold 0.425 (>=), linear alignment; CUDA float32 forward pass and mel frontend on GPU |
| SwiftF0 | lightweight neural | swift-f0 0.3.0 (ONNX Runtime 1.32.0) | official pitch-benchmark v2.1 SwiftF0 adapter: SAMPLE_RATE 16 kHz, ONNX CPU threads=1, default aligned-confidence threshold 0.50; linear confidence alignment |
| FCPE (CUDA GPU) | neural | torchfcpe 0.0.4 bundled fcpe_c_v001.pt | official pitch-benchmark v2.1 FCPE adapter: local_argmax decoder, band mask 32.7-1200 Hz, default aligned-confidence threshold 0.50; CUDA float32 forward pass and mel frontend on GPU; linear confidence alignment |
| Nebula (Rust AVX) | probabilistic DSP | nebula-win-x64-avx | native binary voiced decision (Hz>0); no confidence; nearest-neighbour alignment |
| Praat | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.60; Praat autocorrelation defaults |
| SHS | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.50 on aligned strength |
| RAPT | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.325; voice_bias mapped to -0.6..0.7 |
| Harvest | signal processing | official pitch-benchmark v2.1 wrapper | official pitch-benchmark v2.1 wrapper: WORLD Harvest, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz; binary voicing with nearest-neighbour alignment |
| SWIPE | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.45; threshold mapped to 0.2..0.5 |
| TorchCREPE (CUDA GPU) | neural | torchcrepe 0.0.24 bundled full.pth (SHA-256 13322560...3539986) | official pitch-benchmark v2.1 TorchCREPE adapter: full-capacity CREPE model, 16 kHz, 16 ms hop, batch_size 256, Viterbi decoder, 32.7-1200 Hz, default aligned-periodicity threshold 0.525; CUDA float32 inference, linear confidence alignment |
| DIO | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.475; WORLD DIO + StoneMask |

Classical trackers are unmodified official pitch-benchmark v2.1 wrappers evaluated at 16 kHz, hop 256 samples, shared search range 32.7–1200 Hz and official default thresholds. Neural outputs use the official alignment rules; Nebula's binary voicing uses nearest-neighbour resampling. All trackers are clipped to the shared domain. No threshold is tuned against consistency scores.

## Install

```bash
python -m pip install -e .
# optional classical trackers used in the reference run:
python -m pip install -e '.[classical]'
# TorchCREPE full model (needs a CUDA-enabled torch install for the reference GPU run):
python -m pip install -e '.[crepe]'
```

AstraF0, the externally supplied Nebula Rust AVX DLL and the official RMVPE checkpoint are external artefacts (hashes in `environment.json`). FCPE runs the official adapter's bundled `torchfcpe` model on CUDA GPU in float32; SwiftF0 runs the package's ONNX model on CPU with one thread. RMVPE runs the official pitch-benchmark v2.1 E2E0 architecture and decoding rules on CUDA GPU in float32 with the separately downloaded, SHA-256-verified checkpoint; no weights are redistributed. Place the RMVPE checkpoint at `third_party/rmvpe/rmvpe.pt` or set `PCB_RMVPE_WEIGHTS` to its path. TorchCREPE runs the bundled `torchcrepe` 0.0.24 full-capacity weights with the official pitch-benchmark v2.1 prediction semantics (Viterbi decoding, batch 256) on CUDA in float32; this is the PyTorch TorchCREPE port, not the TensorFlow `crepe` package. DIO and Harvest use unmodified official `pyworld` wrappers on CPU. Set `PCB_ASTRA_SRC`, `PCB_NEBULA_DLL`, `PCB_PITCH_BENCHMARK_SRC`, `PCB_RMVPE_WEIGHTS` and `PCB_TORCHCREPE_DEVICE` if paths/devices differ from the local defaults. Get the original audio from Hugging Face `lars1234/pitch-benchmark` (`eval.tar`, research-only).

## Reproduce

```powershell
python -m pcb manifest
# reference run used isolated per-tracker pools to bound memory
# run trackers in isolated pools (cached baselines/cells are skipped)
python -m pcb run --trackers fcpe --workers 1      # CUDA GPU (FP32)
python -m pcb run --trackers swift --workers 2     # ONNX Runtime CPU
python -m pcb run --trackers rmvpe --workers 2    # CUDA GPU (FP32), official RMVPE checkpoint
python -m pcb run --trackers torchcrepe --workers 2 # CUDA GPU (FP32), TorchCREPE full
python -m pcb run --trackers harvest --workers 16  # CPU WORLD Harvest
python -m pcb run --trackers dio --workers 6      # CPU WORLD DIO + StoneMask
python -m pcb run --trackers nebula --workers 6
python -m pcb run --trackers swipe --workers 2
python -m pcb run --trackers astra --workers 3
python -m pcb run --trackers praat --workers 2
python -m pcb run --trackers rapt --workers 2
python -m pcb run --trackers shs --workers 2
python -m pcb score --root .
python -m pcb report --root .
python -m pytest -q tests
```

Or `scripts/run_full.ps1` / `scripts/run_full.sh`. Results resume from completed JSON cells. `python -m pcb trackers` lists adapters and defaults. Tests cover analytic transforms, metrics, scoring/bootstrap reproducibility and report rendering.

## Repository layout

```
pcb/                  reference implementation (config, manifest, transforms, adapters, metrics, runner, scoring, report)
data/                 source_manifest.json (251 clip hashes; embedded frozen protocol design)
results/              cells/<tracker>/<condition>.json, baselines/*.npz, summary.json, tables/*.csv
reports/              REPORT.md, report.html, figures/*.png|svg
tests/                23 automated tests
scripts/              reproduction launchers
METHODOLOGY.md        full protocol, definitions, threats to validity
environment.json      exact system/library versions and artefact checksums
LICENSE               MIT for PCB code only
THIRD_PARTY.md        dataset/tracker licenses and attribution
CITATION.cff          citation metadata
CHANGELOG.md
```

### Result tables

- [`results/tables/leaderboard.csv`](results/tables/leaderboard.csv) — headline indices with CIs and clean coverage
- [`results/tables/by_condition.csv`](results/tables/by_condition.csv) — all 29 probes × trackers, full diagnostics
- [`results/tables/by_corpus.csv`](results/tables/by_corpus.csv) — per-corpus suites; long form in `by_corpus_condition.csv`
- [`results/tables/pairwise.csv`](results/tables/pairwise.csv) — paired differences, simultaneous intervals, significance

## Citation and license

PCB code: MIT (`LICENSE`). The source audio retains CC BY-NC-SA 4.0 (research-only) and is not redistributed. AstraF0, Nebula, RMVPE, TorchCREPE, Praat/Parselmouth, WORLD/pyworld, SPro/PySPTK, librosa and official wrappers retain their own licenses; see `THIRD_PARTY.md`. If you use the benchmark, cite pitch-benchmark v2.1 and the evaluated trackers; metadata is in `CITATION.cff`. To propose a new tracker, implement the adapter interface and submit a results cell set with a fixed default operating point; do not tune on the probe grid.

