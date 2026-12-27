# Pitch Consistency Benchmark — Report (v1.3.0)

*Generated 2026-12-27 04:02 UTC from the frozen result cells in `results/`.*

> **What this benchmark measures.** PCB measures **consistency / equivariance**, not pitch accuracy. It asks whether a tracker's own clean output is transported according to known physical laws when the audio is directly resampled or reversed, and whether that output stays stable when noise, competing speech or instrumental music is added. No reference pitch labels are used for scoring. The benchmark reuses only the official clean test audio of lars76/pitch-benchmark v2.1. An extractor that is stably wrong (for example, all-unvoiced or constant) can look consistent; clean voiced coverage is reported separately and degenerate no-output trackers are flagged, but PCB is a complement to, not a replacement for, an annotated accuracy benchmark.

## Abstract

We introduce an annotation-free **metamorphic consistency benchmark** built on the 251 clean test clips (10 corpora, 27.3 min, 16 kHz mono) of pitch-benchmark v2.1. Direct band-limited resampling (six symmetric playback-rate shifts) and time reversal probe mathematical equivariance of a tracker's own F0 trajectory; additive white/pink noise, competing speech and instrumental accompaniment at five target-to-background ratios probe stability under interference. Twelve publicly available trackers covering neural, probabilistic and classical signal-processing families are evaluated at fixed provider/default operating points. The co-headline **PCB Score** is the balanced mean of the Geometric Equivariance Index (GEI) and the Interference Stability Index (ISI), with paired clip-cluster bootstrap 95% confidence intervals (20,000 replicates) and multiple-comparison-adjusted pairwise dominance.

## Results at a glance

| # | Tracker | PCB Score [95% CI] | GEI [95% CI] | ISI [95% CI] | Rate avg | Reversal | Noise avg | Speech | Music | Clean voiced coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | AstraF0 | 91.93 [91.53, 92.28] | 96.50 [96.06, 96.86] | 87.36 [86.78, 87.94] | 97.7 | 94.7 | 95.1 | 73.6 | 85.6 | 60.7 |
| 2 | RMVPE (CUDA GPU) | 90.46 [89.91, 90.94] | 95.88 [95.43, 96.25] | 85.05 [84.28, 85.75] | 96.5 | 95.2 | 92.8 | 73.2 | 81.4 | 56.9 |
| 3 | SwiftF0 | 89.71 [89.25, 90.14] | 97.09 [96.79, 97.33] | 82.34 [81.57, 83.07] | 96.9 | 99.1 | 92.2 | 84.3 | 60.7 | 57.6 |
| 4 | FCPE (CUDA GPU) | 87.56 [86.76, 88.21] | 96.02 [95.53, 96.43] | 79.10 [77.87, 80.11] | 96.4 | 96.3 | 88.9 | 74.4 | 64.3 | 56.3 |
| 5 | Nebula (Rust AVX) | 80.54 [79.58, 81.52] | 93.98 [93.04, 94.84] | 67.11 [65.88, 68.39] | 93.6 | 97.4 | 70.3 | 68.5 | 59.3 | 64.7 |
| 6 | Praat | 78.83 [78.29, 79.22] | 96.35 [96.02, 96.60] | 61.31 [60.44, 61.98] | 96.0 | 99.1 | 61.6 | 70.3 | 51.8 | 59.3 |
| 7 | SHS | 77.62 [76.68, 78.33] | 90.49 [89.51, 91.25] | 64.75 [63.70, 65.60] | 90.0 | 97.7 | 62.2 | 73.7 | 61.0 | 63.0 |
| 8 | RAPT | 74.14 [73.37, 74.80] | 89.02 [88.10, 89.79] | 59.27 [58.38, 60.06] | 89.3 | 89.4 | 57.3 | 69.8 | 52.6 | 59.0 |
| 9 | Harvest | 71.60 [70.71, 72.44] | 85.85 [85.04, 86.63] | 57.35 [56.21, 58.44] | 85.4 | 88.7 | 57.1 | 64.6 | 50.6 | 75.4 |
| 10 | SWIPE | 70.85 [69.89, 71.72] | 85.02 [84.00, 85.95] | 56.68 [55.54, 57.68] | 84.9 | 90.1 | 50.6 | 66.7 | 58.9 | 64.8 |
| 11 | TorchCREPE (CUDA GPU) | 69.57 [65.90, 72.23] | 80.57 [76.43, 85.83] | 58.58 [54.41, 60.69] | 82.5 | 78.7 | 53.2 | 67.3 | 60.7 | 42.9 |
| 12 | DIO | 68.81 [67.91, 69.69] | 87.07 [86.28, 87.85] | 50.55 [49.18, 51.88] | 86.1 | 94.5 | 45.0 | 61.9 | 50.3 | 57.7 |

All scores are percentages (higher is better). **PCB = 0.5·GEI + 0.5·ISI**; GEI averages the nine geometric probes (six rate shifts, reversal, two reversal×rate probes); ISI averages the 20 interference cells (4 interference types × 5 TBR levels). Rate/reversal/noise/speech/music columns are arithmetic means of their respective E2E@50 condition rates. CI: 95% percentile interval from paired clip-cluster bootstrap. **Clean voiced coverage** is the percentage of valid clean frames on which a tracker emits voiced pitch; it is an activity diagnostic, not an accuracy measure, and is not part of the score.

**End-to-end consistency @50c (E2E@50, primary endpoint).** For a probe $T$ with output $E(Tx)$ and baseline $E(x)$, E2E@50 is the fraction of clean baseline voiced frames (inside the shared pitch domain) whose transported expected trajectory is matched by the probe output both in voicing and frequency within 50 cents. Dropped voicing counts as failure. This single endpoint therefore penalises pitch drift, octave changes and voicing instability together. Conditional pitch agreement among jointly voiced frames, voiced retention, unvoiced retention and octave-inconsistency rates are reported in the diagnostic tables.

### Headline figures

![Headline indices with paired-bootstrap 95% CI](figures/fig3_suite_scores.png)

![Geometric equivariance vs playback-rate shift](figures/fig1_geometric_equivariance.png)

![Interference stability curves](figures/fig2_interference_curves.png)

## Key observations

- **Headline.** AstraF0 (91.93) > RMVPE (CUDA GPU) (90.46) > SwiftF0 (89.71) > FCPE (CUDA GPU) (87.56) > Nebula (Rust AVX) (80.54) > Praat (78.83) > SHS (77.62) > RAPT (74.14) > Harvest (71.60) > SWIPE (70.85) > TorchCREPE (CUDA GPU) (69.57) > DIO (68.81) on the balanced PCB Score. The spread from best to worst is 23.1 percentage points.
  - AstraF0 vs RMVPE (CUDA GPU): Δ = +1.46 pp; simultaneous interval [+0.91, +2.01] pp; **AstraF0 beats RMVPE (CUDA GPU)**.
  - AstraF0 vs SwiftF0: Δ = +2.21 pp; simultaneous interval [+1.58, +2.85] pp; **AstraF0 beats SwiftF0**.
  - AstraF0 vs FCPE (CUDA GPU): Δ = +4.36 pp; simultaneous interval [+3.30, +5.43] pp; **AstraF0 beats FCPE (CUDA GPU)**.
  - AstraF0 vs Nebula (Rust AVX): Δ = +11.38 pp; simultaneous interval [+9.93, +12.84] pp; **AstraF0 beats Nebula (Rust AVX)**.
  - AstraF0 vs Praat: Δ = +13.10 pp; simultaneous interval [+12.37, +13.83] pp; **AstraF0 beats Praat**.
  - AstraF0 vs SHS: Δ = +14.31 pp; simultaneous interval [+13.08, +15.53] pp; **AstraF0 beats SHS**.
  - AstraF0 vs RAPT: Δ = +17.78 pp; simultaneous interval [+16.79, +18.78] pp; **AstraF0 beats RAPT**.
  - AstraF0 vs Harvest: Δ = +20.33 pp; simultaneous interval [+19.00, +21.65] pp; **AstraF0 beats Harvest**.
  - AstraF0 vs SWIPE: Δ = +21.08 pp; simultaneous interval [+19.68, +22.48] pp; **AstraF0 beats SWIPE**.
  - AstraF0 vs TorchCREPE (CUDA GPU): Δ = +22.36 pp; simultaneous interval [+17.32, +27.39] pp; **AstraF0 beats TorchCREPE (CUDA GPU)**.
  - AstraF0 vs DIO: Δ = +23.12 pp; simultaneous interval [+21.72, +24.52] pp; **AstraF0 beats DIO**.
  - RMVPE (CUDA GPU) vs SwiftF0: Δ = +0.75 pp; simultaneous interval [-0.02, +1.53] pp; not resolved.
  - RMVPE (CUDA GPU) vs FCPE (CUDA GPU): Δ = +2.90 pp; simultaneous interval [+1.88, +3.92] pp; **RMVPE (CUDA GPU) beats FCPE (CUDA GPU)**.
  - RMVPE (CUDA GPU) vs Nebula (Rust AVX): Δ = +9.92 pp; simultaneous interval [+8.43, +11.41] pp; **RMVPE (CUDA GPU) beats Nebula (Rust AVX)**.
  - RMVPE (CUDA GPU) vs Praat: Δ = +11.64 pp; simultaneous interval [+10.77, +12.50] pp; **RMVPE (CUDA GPU) beats Praat**.
  - RMVPE (CUDA GPU) vs SHS: Δ = +12.84 pp; simultaneous interval [+11.50, +14.19] pp; **RMVPE (CUDA GPU) beats SHS**.
  - RMVPE (CUDA GPU) vs RAPT: Δ = +16.32 pp; simultaneous interval [+15.32, +17.33] pp; **RMVPE (CUDA GPU) beats RAPT**.
  - RMVPE (CUDA GPU) vs Harvest: Δ = +18.86 pp; simultaneous interval [+17.44, +20.29] pp; **RMVPE (CUDA GPU) beats Harvest**.
  - RMVPE (CUDA GPU) vs SWIPE: Δ = +19.62 pp; simultaneous interval [+18.22, +21.01] pp; **RMVPE (CUDA GPU) beats SWIPE**.
  - RMVPE (CUDA GPU) vs TorchCREPE (CUDA GPU): Δ = +20.89 pp; simultaneous interval [+15.89, +25.90] pp; **RMVPE (CUDA GPU) beats TorchCREPE (CUDA GPU)**.
  - RMVPE (CUDA GPU) vs DIO: Δ = +21.65 pp; simultaneous interval [+20.15, +23.16] pp; **RMVPE (CUDA GPU) beats DIO**.
  - SwiftF0 vs FCPE (CUDA GPU): Δ = +2.15 pp; simultaneous interval [+1.22, +3.08] pp; **SwiftF0 beats FCPE (CUDA GPU)**.
  - SwiftF0 vs Nebula (Rust AVX): Δ = +9.17 pp; simultaneous interval [+7.54, +10.80] pp; **SwiftF0 beats Nebula (Rust AVX)**.
  - SwiftF0 vs Praat: Δ = +10.88 pp; simultaneous interval [+10.06, +11.71] pp; **SwiftF0 beats Praat**.
  - SwiftF0 vs SHS: Δ = +12.09 pp; simultaneous interval [+10.81, +13.37] pp; **SwiftF0 beats SHS**.
  - SwiftF0 vs RAPT: Δ = +15.57 pp; simultaneous interval [+14.47, +16.67] pp; **SwiftF0 beats RAPT**.
  - SwiftF0 vs Harvest: Δ = +18.11 pp; simultaneous interval [+16.80, +19.42] pp; **SwiftF0 beats Harvest**.
  - SwiftF0 vs SWIPE: Δ = +18.86 pp; simultaneous interval [+17.43, +20.30] pp; **SwiftF0 beats SWIPE**.
  - SwiftF0 vs TorchCREPE (CUDA GPU): Δ = +20.14 pp; simultaneous interval [+15.10, +25.18] pp; **SwiftF0 beats TorchCREPE (CUDA GPU)**.
  - SwiftF0 vs DIO: Δ = +20.90 pp; simultaneous interval [+19.51, +22.30] pp; **SwiftF0 beats DIO**.
  - FCPE (CUDA GPU) vs Nebula (Rust AVX): Δ = +7.02 pp; simultaneous interval [+5.17, +8.87] pp; **FCPE (CUDA GPU) beats Nebula (Rust AVX)**.
  - FCPE (CUDA GPU) vs Praat: Δ = +8.73 pp; simultaneous interval [+7.58, +9.89] pp; **FCPE (CUDA GPU) beats Praat**.
  - FCPE (CUDA GPU) vs SHS: Δ = +9.94 pp; simultaneous interval [+8.38, +11.51] pp; **FCPE (CUDA GPU) beats SHS**.
  - FCPE (CUDA GPU) vs RAPT: Δ = +13.42 pp; simultaneous interval [+12.24, +14.60] pp; **FCPE (CUDA GPU) beats RAPT**.
  - FCPE (CUDA GPU) vs Harvest: Δ = +15.96 pp; simultaneous interval [+14.44, +17.49] pp; **FCPE (CUDA GPU) beats Harvest**.
  - FCPE (CUDA GPU) vs SWIPE: Δ = +16.71 pp; simultaneous interval [+15.18, +18.24] pp; **FCPE (CUDA GPU) beats SWIPE**.
  - FCPE (CUDA GPU) vs TorchCREPE (CUDA GPU): Δ = +17.99 pp; simultaneous interval [+12.97, +23.01] pp; **FCPE (CUDA GPU) beats TorchCREPE (CUDA GPU)**.
  - FCPE (CUDA GPU) vs DIO: Δ = +18.75 pp; simultaneous interval [+17.01, +20.49] pp; **FCPE (CUDA GPU) beats DIO**.
  - Nebula (Rust AVX) vs Praat: Δ = +1.71 pp; simultaneous interval [+0.17, +3.26] pp; **Nebula (Rust AVX) beats Praat**.
  - Nebula (Rust AVX) vs SHS: Δ = +2.92 pp; simultaneous interval [+1.24, +4.60] pp; **Nebula (Rust AVX) beats SHS**.
  - Nebula (Rust AVX) vs RAPT: Δ = +6.40 pp; simultaneous interval [+4.80, +8.00] pp; **Nebula (Rust AVX) beats RAPT**.
  - Nebula (Rust AVX) vs Harvest: Δ = +8.94 pp; simultaneous interval [+7.31, +10.58] pp; **Nebula (Rust AVX) beats Harvest**.
  - Nebula (Rust AVX) vs SWIPE: Δ = +9.69 pp; simultaneous interval [+7.99, +11.40] pp; **Nebula (Rust AVX) beats SWIPE**.
  - Nebula (Rust AVX) vs TorchCREPE (CUDA GPU): Δ = +10.97 pp; simultaneous interval [+5.66, +16.29] pp; **Nebula (Rust AVX) beats TorchCREPE (CUDA GPU)**.
  - Nebula (Rust AVX) vs DIO: Δ = +11.73 pp; simultaneous interval [+9.99, +13.48] pp; **Nebula (Rust AVX) beats DIO**.
  - Praat vs SHS: Δ = +1.21 pp; simultaneous interval [+0.11, +2.31] pp; **Praat beats SHS**.
  - Praat vs RAPT: Δ = +4.69 pp; simultaneous interval [+3.78, +5.59] pp; **Praat beats RAPT**.
  - Praat vs Harvest: Δ = +7.23 pp; simultaneous interval [+5.85, +8.61] pp; **Praat beats Harvest**.
  - Praat vs SWIPE: Δ = +7.98 pp; simultaneous interval [+6.60, +9.36] pp; **Praat beats SWIPE**.
  - Praat vs TorchCREPE (CUDA GPU): Δ = +9.26 pp; simultaneous interval [+4.32, +14.20] pp; **Praat beats TorchCREPE (CUDA GPU)**.
  - Praat vs DIO: Δ = +10.02 pp; simultaneous interval [+8.50, +11.54] pp; **Praat beats DIO**.
  - SHS vs RAPT: Δ = +3.48 pp; simultaneous interval [+2.11, +4.85] pp; **SHS beats RAPT**.
  - SHS vs Harvest: Δ = +6.02 pp; simultaneous interval [+4.69, +7.36] pp; **SHS beats Harvest**.
  - SHS vs SWIPE: Δ = +6.77 pp; simultaneous interval [+5.35, +8.19] pp; **SHS beats SWIPE**.
  - SHS vs TorchCREPE (CUDA GPU): Δ = +8.05 pp; simultaneous interval [+3.15, +12.95] pp; **SHS beats TorchCREPE (CUDA GPU)**.
  - SHS vs DIO: Δ = +8.81 pp; simultaneous interval [+7.31, +10.32] pp; **SHS beats DIO**.
  - RAPT vs Harvest: Δ = +2.54 pp; simultaneous interval [+1.11, +3.97] pp; **RAPT beats Harvest**.
  - RAPT vs SWIPE: Δ = +3.29 pp; simultaneous interval [+1.89, +4.70] pp; **RAPT beats SWIPE**.
  - RAPT vs TorchCREPE (CUDA GPU): Δ = +4.57 pp; simultaneous interval [-0.41, +9.55] pp; not resolved.
  - RAPT vs DIO: Δ = +5.33 pp; simultaneous interval [+3.72, +6.95] pp; **RAPT beats DIO**.
  - Harvest vs SWIPE: Δ = +0.75 pp; simultaneous interval [-0.71, +2.21] pp; not resolved.
  - Harvest vs TorchCREPE (CUDA GPU): Δ = +2.03 pp; simultaneous interval [-3.20, +7.26] pp; not resolved.
  - Harvest vs DIO: Δ = +2.79 pp; simultaneous interval [+1.27, +4.31] pp; **Harvest beats DIO**.
  - SWIPE vs TorchCREPE (CUDA GPU): Δ = +1.28 pp; simultaneous interval [-3.67, +6.22] pp; not resolved.
  - SWIPE vs DIO: Δ = +2.04 pp; simultaneous interval [+0.48, +3.60] pp; **SWIPE beats DIO**.
  - TorchCREPE (CUDA GPU) vs DIO: Δ = +0.76 pp; simultaneous interval [-4.39, +5.91] pp; not resolved.
- **Geometric equivariance**: best SwiftF0 (97.1% E2E@50); lowest TorchCREPE (CUDA GPU) (80.6%).
- **Time reversal**: best SwiftF0 (99.1% E2E@50); lowest TorchCREPE (CUDA GPU) (78.7%).
- **Noise stability**: best AstraF0 (95.1% E2E@50); lowest DIO (45.0%).
- **Competing-speech stability**: best SwiftF0 (84.3% E2E@50); lowest DIO (61.9%).
- **Instrumental-accompaniment stability**: best AstraF0 (85.6% E2E@50); lowest DIO (50.3%).
- **Interference stability**: best AstraF0 (87.4% E2E@50); lowest DIO (50.5%).

### What the curves show

- **AstraF0**: rate-shift E2E@50 ranges 97.1–97.8% (all six shifts); reversal 94.7%; noise avg 95.1%, speech 73.6%, music 85.6%. Clean voiced coverage 60.7%.
- **RMVPE (CUDA GPU)**: rate-shift E2E@50 ranges 95.5–97.0% (all six shifts); reversal 95.2%; noise avg 92.8%, speech 73.2%, music 81.4%. Clean voiced coverage 56.9%.
- **SwiftF0**: rate-shift E2E@50 ranges 96.3–97.2% (all six shifts); reversal 99.1%; noise avg 92.2%, speech 84.3%, music 60.7%. Clean voiced coverage 57.6%.
- **FCPE (CUDA GPU)**: rate-shift E2E@50 ranges 95.8–96.8% (all six shifts); reversal 96.3%; noise avg 88.9%, speech 74.4%, music 64.3%. Clean voiced coverage 56.3%.
- **Nebula (Rust AVX)**: rate-shift E2E@50 ranges 92.1–94.5% (all six shifts); reversal 97.4%; noise avg 70.3%, speech 68.5%, music 59.3%. Clean voiced coverage 64.7%.
- **Praat**: rate-shift E2E@50 ranges 94.8–97.0% (all six shifts); reversal 99.1%; noise avg 61.6%, speech 70.3%, music 51.8%. Clean voiced coverage 59.3%.
- **SHS**: rate-shift E2E@50 ranges 88.5–91.6% (all six shifts); reversal 97.7%; noise avg 62.2%, speech 73.7%, music 61.0%. Clean voiced coverage 63.0%.
- **RAPT**: rate-shift E2E@50 ranges 87.3–90.2% (all six shifts); reversal 89.4%; noise avg 57.3%, speech 69.8%, music 52.6%. Clean voiced coverage 59.0%.
- **Harvest**: rate-shift E2E@50 ranges 82.3–87.1% (all six shifts); reversal 88.7%; noise avg 57.1%, speech 64.6%, music 50.6%. Clean voiced coverage 75.4%.
- **SWIPE**: rate-shift E2E@50 ranges 84.1–85.4% (all six shifts); reversal 90.1%; noise avg 50.6%, speech 66.7%, music 58.9%. Clean voiced coverage 64.8%.
- **TorchCREPE (CUDA GPU)**: rate-shift E2E@50 ranges 69.1–90.4% (all six shifts); reversal 78.7%; noise avg 53.2%, speech 67.3%, music 60.7%. Clean voiced coverage 42.9%.
- **DIO**: rate-shift E2E@50 ranges 80.6–89.0% (all six shifts); reversal 94.5%; noise avg 45.0%, speech 61.9%, music 50.3%. Clean voiced coverage 57.7%.

At the lowest target-to-background ratio (-5 dB), mean E2E@50 across trackers by interference family: White noise 40.6%, Pink noise 35.2%, Competing speech 48.2%, Instrumental accompaniment 29.5%.

## 1. Geometric equivariance

Direct resampling by playback factor $r=2^{s/12}$ defines $y(t)=x(rt)$: every frequency and F0 scales by $r$, duration by $1/r$, and the expected tracked trajectory is $f_y(t/r)\approx r f_x(t)$ on the clean frame times $t$. Time reversal defines $y[n]=x[N-1-n]$ with $f_y(t)\approx f_x(T_{\rm rev}-t)$ and unchanged frequency. Frames within 100 ms of either edge are excluded. Residual $\delta=1200\log_2(f_{\rm aug}/(r f_{\rm clean}))$ is measured on jointly voiced frames; |δ|<50 cents is a pitch-consistent frame. Rate shifts use rational polyphase approximations of $2^{s/12}$ (denominator ≤ 500); actual factors are recorded in each cell.

### 1.1 Rate curve — E2E@50 (%)
| Tracker | -4 st | -2 st | -1 st | +1 st | +2 st | +4 st | Mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 97.8 | 97.7 | 97.7 | **97.8** | 97.8 | 97.1 | 97.7 |
| RMVPE (CUDA GPU) | 95.5 | 96.9 | 97.0 | 97.0 | **97.0** | 95.6 | 96.5 |
| SwiftF0 | 96.7 | 97.0 | **97.2** | 97.0 | 97.1 | 96.3 | 96.9 |
| FCPE (CUDA GPU) | 96.0 | 96.4 | 96.6 | 96.5 | **96.8** | 95.8 | 96.4 |
| Nebula (Rust AVX) | 93.5 | 93.9 | **94.5** | 94.4 | 93.4 | 92.1 | 93.6 |
| Praat | 94.8 | 95.6 | 96.7 | **97.0** | 96.6 | 95.6 | 96.0 |
| SHS | 89.7 | 89.6 | 90.9 | **91.6** | 88.5 | 89.5 | 90.0 |
| RAPT | 89.8 | 90.2 | **90.2** | 89.5 | 88.8 | 87.3 | 89.3 |
| Harvest | 87.0 | **87.1** | 86.8 | 84.7 | 84.4 | 82.3 | 85.4 |
| SWIPE | 84.1 | 85.2 | **85.4** | 85.2 | 85.2 | 84.7 | 84.9 |
| TorchCREPE (CUDA GPU) | 81.3 | 87.2 | **90.4** | 89.4 | 77.8 | 69.1 | 82.5 |
| DIO | 88.4 | **89.0** | 88.4 | 86.1 | 84.2 | 80.6 | 86.1 |

### 1.2 Reversal and reversal×rate — E2E@50 (%)
| Tracker | reversal | reverse + -2 st | reverse + +2 st |
|---|---:|---:|---:|
| AstraF0 | **94.7** | 94.0 | 93.8 |
| RMVPE (CUDA GPU) | **95.2** | 94.3 | 94.4 |
| SwiftF0 | **99.1** | 96.8 | 96.7 |
| FCPE (CUDA GPU) | **96.3** | 94.8 | 95.0 |
| Nebula (Rust AVX) | **97.4** | 93.7 | 93.0 |
| Praat | **99.1** | 95.6 | 96.2 |
| SHS | **97.7** | 89.1 | 88.0 |
| RAPT | **89.4** | 88.4 | 87.5 |
| Harvest | **88.7** | 86.7 | 85.0 |
| SWIPE | **90.1** | 84.0 | 81.4 |
| TorchCREPE (CUDA GPU) | **78.7** | 78.2 | 72.9 |
| DIO | **94.5** | 88.6 | 83.9 |

### 1.3 Conditional pitch agreement @50c, both voiced (%)
| Tracker | rate -4 st | rate -2 st | rate -1 st | rate +1 st | rate +2 st | rate +4 st | Reversal |
|---|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 99.04 | 98.98 | **99.17** | 99.16 | 99.07 | 98.67 | 96.25 |
| RMVPE (CUDA GPU) | 99.32 | 99.48 | **99.62** | 99.41 | 99.35 | 98.63 | 99.02 |
| SwiftF0 | 99.13 | 99.21 | 99.18 | 99.09 | 99.08 | 98.63 | **99.74** |
| FCPE (CUDA GPU) | 99.44 | 99.59 | **99.62** | 99.50 | 99.38 | 99.00 | 99.51 |
| Nebula (Rust AVX) | 96.51 | 96.52 | 96.94 | 96.70 | 96.26 | 96.12 | **98.54** |
| Praat | 98.13 | 98.64 | 98.88 | 98.78 | 98.58 | 97.75 | **99.83** |
| SHS | 95.29 | 95.40 | 95.91 | 96.35 | 95.66 | 95.63 | **98.95** |
| RAPT | 92.12 | 92.17 | 92.29 | 91.68 | 91.31 | 90.35 | **94.05** |
| Harvest | **92.32** | 91.70 | 91.40 | 89.43 | 88.78 | 86.51 | 92.16 |
| SWIPE | 91.92 | 92.06 | 92.45 | 92.36 | 91.62 | 90.87 | **95.17** |
| TorchCREPE (CUDA GPU) | 99.83 | **99.84** | 99.84 | 99.71 | 99.56 | 99.59 | 99.78 |
| DIO | 94.12 | 93.63 | 93.19 | 93.04 | 92.97 | 92.61 | **97.33** |

### 1.4 Voiced retention (%) and unvoiced retention (%)
**Voiced frames retained after probe**

| Tracker | rate -4 st | rate -2 st | rate -1 st | rate +1 st | rate +2 st | rate +4 st | Reversal |
|---|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 98.7 | **98.7** | 98.6 | 98.7 | 98.7 | 98.4 | 98.3 |
| RMVPE (CUDA GPU) | 96.1 | 97.4 | 97.4 | 97.6 | **97.6** | 96.9 | 96.2 |
| SwiftF0 | 97.5 | 97.8 | 98.0 | 97.8 | 98.0 | 97.6 | **99.3** |
| FCPE (CUDA GPU) | 96.5 | 96.8 | 97.0 | 97.0 | **97.4** | 96.7 | 96.7 |
| Nebula (Rust AVX) | 96.4 | 97.0 | 97.3 | 97.4 | 96.7 | 95.4 | **98.8** |
| Praat | 96.6 | 96.9 | 97.8 | 98.2 | 97.9 | 97.8 | **99.2** |
| SHS | 94.1 | 93.8 | 94.7 | 95.0 | 92.4 | 93.5 | **98.7** |
| RAPT | 97.4 | **97.8** | 97.7 | 97.5 | 97.3 | 96.6 | 95.0 |
| Harvest | 94.1 | 94.8 | 94.8 | 94.6 | 94.9 | 94.9 | **96.2** |
| SWIPE | 91.1 | 92.2 | 92.0 | 92.0 | 92.9 | 92.7 | **94.5** |
| TorchCREPE (CUDA GPU) | 81.5 | 87.3 | **90.6** | 89.7 | 78.1 | 69.4 | 78.9 |
| DIO | 93.8 | 95.0 | 94.8 | 92.4 | 90.4 | 86.7 | **97.0** |

**Unvoiced frames that stay unvoiced**

| Tracker | rate -4 st | rate -2 st | rate -1 st | rate +1 st | rate +2 st | rate +4 st | Reversal |
|---|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 95.6 | 96.1 | **96.7** | 96.0 | 96.3 | 94.9 | 95.1 |
| RMVPE (CUDA GPU) | **97.5** | 97.3 | 97.0 | 96.3 | 96.0 | 94.8 | 94.2 |
| SwiftF0 | 97.2 | 97.5 | 97.6 | 96.8 | 96.9 | 95.9 | **98.9** |
| FCPE (CUDA GPU) | 95.2 | 94.7 | 95.4 | 94.7 | 94.2 | 91.9 | **96.8** |
| Nebula (Rust AVX) | 94.0 | 94.5 | 95.4 | 95.3 | 94.9 | 94.9 | **98.2** |
| Praat | 96.9 | 97.1 | 97.6 | 95.9 | 95.7 | 93.3 | **98.3** |
| SHS | 88.8 | 91.4 | 90.9 | 89.4 | 92.2 | 89.6 | **97.4** |
| RAPT | 95.6 | 96.0 | **96.2** | 96.1 | 96.1 | 95.9 | 93.0 |
| Harvest | 84.1 | 83.2 | 86.7 | 81.7 | 82.8 | 78.3 | **87.1** |
| SWIPE | 85.0 | 84.5 | 86.0 | 84.7 | 82.7 | 79.8 | **89.8** |
| TorchCREPE (CUDA GPU) | 93.2 | 94.4 | 95.1 | **95.3** | 94.0 | 94.1 | 94.1 |
| DIO | 85.9 | 88.8 | 90.4 | 92.3 | 93.2 | 92.7 | **95.5** |

### 1.5 Rate curve — median absolute residual among jointly voiced frames (cents)
| Tracker | -4 st | -2 st | -1 st | +1 st | +2 st | +4 st | Reversal |
|---|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 1.92 | 1.83 | **1.70** | 1.89 | 2.20 | 2.78 | 5.62 |
| RMVPE (CUDA GPU) | 2.63 | **2.06** | 2.30 | 2.63 | 2.64 | 7.42 | 3.32 |
| SwiftF0 | 3.50 | 3.07 | 3.44 | 3.71 | 3.27 | 4.09 | **0.84** |
| FCPE (CUDA GPU) | 7.88 | 2.03 | **1.97** | 2.27 | 2.69 | 8.34 | 3.21 |
| Nebula (Rust AVX) | 3.29 | 2.82 | 2.72 | 3.39 | 4.21 | 10.28 | **1.23** |
| Praat | 4.04 | 1.42 | 0.99 | 1.33 | 1.89 | 3.25 | **0.42** |
| SHS | 4.28 | 2.99 | 2.44 | 3.21 | 3.76 | 5.88 | **0.84** |
| RAPT | 13.89 | 12.14 | 8.90 | 11.11 | 16.91 | 18.00 | **3.76** |
| Harvest | 2.73 | 3.14 | 3.23 | 4.20 | 4.85 | 6.31 | **2.04** |
| SWIPE | 8.79 | 11.80 | 8.79 | 6.90 | 13.19 | 11.80 | **4.46** |
| TorchCREPE (CUDA GPU) | 9.58 | 9.33 | 9.62 | 11.39 | 9.73 | 9.62 | **8.74** |
| DIO | 3.55 | 4.02 | 4.17 | 4.50 | 4.90 | 5.09 | **1.94** |

*Median |δ| is first computed per source clip and then averaged equally over clips (clip-macro).*

### 1.6 Reversal×rate conditional agreement and octave inconsistency
**Conditional pitch agreement @50c, both voiced (%)**

| Tracker | reverse + -2 st | reverse + +2 st |
|---|---:|---:|
| AstraF0 | 95.85 | **95.91** |
| RMVPE (CUDA GPU) | **98.93** | 98.66 |
| SwiftF0 | **99.20** | 98.93 |
| FCPE (CUDA GPU) | **99.19** | 98.99 |
| Nebula (Rust AVX) | **96.58** | 96.29 |
| Praat | **98.71** | 98.59 |
| SHS | 95.05 | **95.47** |
| RAPT | **92.59** | 92.07 |
| Harvest | **91.50** | 89.39 |
| SWIPE | **91.26** | 89.60 |
| TorchCREPE (CUDA GPU) | **99.79** | 99.30 |
| DIO | **93.54** | 92.78 |

**Octave inconsistency rate among jointly voiced frames (%) = P(1100≤δ≤1300) + P(−1300≤δ≤−1100)**

| Tracker | reverse + -2 st | reverse + +2 st |
|---|---:|---:|
| AstraF0 | **0.10** | 0.11 |
| RMVPE (CUDA GPU) | 0.22 | **0.16** |
| SwiftF0 | **0.11** | 0.12 |
| FCPE (CUDA GPU) | **0.20** | 0.22 |
| Nebula (Rust AVX) | 0.09 | **0.03** |
| Praat | **0.12** | 0.15 |
| SHS | **0.14** | 0.19 |
| RAPT | **1.32** | 1.67 |
| Harvest | **0.35** | 0.35 |
| SWIPE | **0.90** | 1.56 |
| TorchCREPE (CUDA GPU) | 0.02 | **0.01** |
| DIO | **0.23** | 0.33 |

## 2. Interference stability

For additive interference the target clean waveform is $x$ and the source clip is the interference donor pool from the same official dataset. $y=x+\alpha b$ with 20log10(rms(x)/rms(αb))=TBR over the whole clip; one global peak-guard gain is applied only if |y| would exceed 0.999. Target F0 is unchanged by addition, so the expected track remains the tracker's own clean output at the same original frame times. This axis is therefore **stability/drift relative to the clean baseline**, not an exact analytic label transport; the baseline output is the reference by construction. TBR levels: +20, +10, +5, +0, -5 dB. Interference beds are paired across levels: the same per-clip noise seed or donor crop is scaled to each TBR.

Noise: white Gaussian and 1/f pink (unit RMS after DC removal). Competing speech: real speech from the official speech corpora, excluding the target's own corpus. Instrumental accompaniment: two real clean instrumental recordings (Bach10Synth + URMP, excluding the target clip if present), RMS-equal summed into a two-line accompaniment bed. RNG seeds are SHA-256 of stable identifiers; donors require no new annotations.

### 2.1 White noise — E2E@50 (%)

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **99.1** | 98.2 | 97.1 | 95.3 | 91.9 | 95.1 |
| RMVPE (CUDA GPU) | **98.5** | 97.5 | 96.0 | 93.8 | 88.5 | 92.8 |
| SwiftF0 | **98.3** | 97.4 | 96.2 | 93.9 | 86.9 | 92.2 |
| FCPE (CUDA GPU) | **96.3** | 94.3 | 93.1 | 90.2 | 81.0 | 88.9 |
| Nebula (Rust AVX) | **91.6** | 86.5 | 81.6 | 72.4 | 53.9 | 70.3 |
| Praat | **96.8** | 83.0 | 63.5 | 31.8 | 5.1 | 61.6 |
| SHS | **91.0** | 80.1 | 66.0 | 41.0 | 11.4 | 62.2 |
| RAPT | **94.1** | 78.9 | 60.3 | 27.6 | 2.5 | 57.3 |
| Harvest | **81.2** | 75.0 | 67.2 | 52.7 | 30.2 | 57.1 |
| SWIPE | **85.8** | 74.0 | 59.3 | 38.8 | 13.1 | 50.6 |
| TorchCREPE (CUDA GPU) | **94.5** | 79.8 | 62.6 | 37.9 | 9.0 | 53.2 |
| DIO | **89.1** | 77.9 | 63.0 | 38.0 | 13.2 | 45.0 |

### 2.2 Pink noise — E2E@50 (%)

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **98.7** | 97.1 | 95.2 | 92.1 | 86.0 | 95.1 |
| RMVPE (CUDA GPU) | **98.1** | 96.0 | 93.6 | 88.3 | 77.7 | 92.8 |
| SwiftF0 | **97.7** | 95.7 | 93.5 | 87.6 | 74.3 | 92.2 |
| FCPE (CUDA GPU) | **96.0** | 94.1 | 91.2 | 84.7 | 67.7 | 88.9 |
| Nebula (Rust AVX) | **88.8** | 79.9 | 69.1 | 50.7 | 28.4 | 70.3 |
| Praat | **98.0** | 88.9 | 75.5 | 53.0 | 20.0 | 61.6 |
| SHS | **91.7** | 83.5 | 73.6 | 55.3 | 28.1 | 62.2 |
| RAPT | **95.3** | 84.4 | 71.1 | 45.9 | 13.0 | 57.3 |
| Harvest | **79.1** | 71.2 | 60.8 | 39.8 | 13.9 | 57.1 |
| SWIPE | **84.9** | 68.9 | 50.5 | 24.3 | 5.8 | 50.6 |
| TorchCREPE (CUDA GPU) | **92.4** | 72.8 | 52.2 | 24.3 | 6.4 | 53.2 |
| DIO | **81.7** | 51.4 | 26.8 | 7.8 | 0.9 | 45.0 |

### 2.3 Competing speech — E2E@50 (%)

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **98.5** | 92.1 | 80.2 | 59.0 | 38.4 | 73.6 |
| RMVPE (CUDA GPU) | **95.1** | 84.5 | 74.4 | 62.1 | 50.0 | 73.2 |
| SwiftF0 | **97.5** | 91.2 | 85.9 | 78.0 | 68.7 | 84.3 |
| FCPE (CUDA GPU) | **95.4** | 84.8 | 75.3 | 63.5 | 52.7 | 74.4 |
| Nebula (Rust AVX) | **88.1** | 75.8 | 68.0 | 59.7 | 51.0 | 68.5 |
| Praat | **95.7** | 81.5 | 70.9 | 57.1 | 46.2 | 70.3 |
| SHS | **93.1** | 84.3 | 75.5 | 63.5 | 52.1 | 73.7 |
| RAPT | **94.4** | 81.0 | 69.4 | 57.1 | 47.3 | 69.8 |
| Harvest | **82.5** | 73.5 | 65.4 | 55.0 | 46.6 | 64.6 |
| SWIPE | **84.3** | 74.5 | 69.3 | 57.9 | 47.5 | 66.7 |
| TorchCREPE (CUDA GPU) | **93.7** | 84.9 | 71.7 | 49.1 | 36.9 | 67.3 |
| DIO | **88.0** | 71.7 | 59.8 | 49.5 | 40.6 | 61.9 |

### 2.4 Instrumental accompaniment — E2E@50 (%)

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **98.4** | 95.9 | 92.3 | 82.4 | 59.1 | 85.6 |
| RMVPE (CUDA GPU) | **95.9** | 90.8 | 85.1 | 75.3 | 59.8 | 81.4 |
| SwiftF0 | **94.7** | 76.8 | 60.6 | 43.4 | 28.1 | 60.7 |
| FCPE (CUDA GPU) | **92.7** | 80.3 | 68.0 | 50.3 | 30.3 | 64.3 |
| Nebula (Rust AVX) | **84.0** | 69.2 | 59.3 | 48.1 | 36.1 | 59.3 |
| Praat | **93.8** | 70.0 | 49.4 | 29.8 | 16.2 | 51.8 |
| SHS | **90.2** | 79.6 | 66.3 | 45.4 | 23.4 | 61.0 |
| RAPT | **91.8** | 69.9 | 51.2 | 32.1 | 17.9 | 52.6 |
| Harvest | **77.5** | 65.4 | 52.8 | 36.1 | 21.1 | 50.6 |
| SWIPE | **85.1** | 73.2 | 63.0 | 45.1 | 27.9 | 58.9 |
| TorchCREPE (CUDA GPU) | **92.6** | 82.4 | 67.2 | 43.4 | 17.7 | 60.7 |
| DIO | **85.7** | 67.7 | 49.8 | 31.5 | 16.8 | 50.3 |

### 2.5 Aggregate interference scores by type (E2E@50, %)
| Tracker | Noise (white+pink avg) | Competing speech | Instrumental music | ISI (all 20 cells) |
|---|---:|---:|---:|---:|
| AstraF0 | **95.09** | 73.63 | 85.62 | 87.36 |
| RMVPE (CUDA GPU) | **92.80** | 73.20 | 81.39 | 85.05 |
| SwiftF0 | **92.18** | 84.26 | 60.73 | 82.34 |
| FCPE (CUDA GPU) | **88.86** | 74.35 | 64.33 | 79.10 |
| Nebula (Rust AVX) | **70.29** | 68.51 | 59.34 | 67.11 |
| Praat | 61.56 | **70.28** | 51.83 | 61.31 |
| SHS | 62.18 | **73.67** | 60.97 | 64.75 |
| RAPT | 57.32 | **69.84** | 52.60 | 59.27 |
| Harvest | 57.11 | **64.59** | 50.58 | 57.35 |
| SWIPE | 50.56 | **66.71** | 58.88 | 56.68 |
| TorchCREPE (CUDA GPU) | 53.18 | **67.27** | 60.66 | 58.58 |
| DIO | 44.98 | **61.92** | 50.31 | 50.55 |

### 2.6 Conditional pitch agreement @50c among jointly voiced frames — interference

**White noise**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB |
|---|---:|---:|---:|---:|---:|
| AstraF0 | **99.8** | 99.4 | 98.7 | 97.5 | 95.1 |
| RMVPE (CUDA GPU) | **99.7** | 99.5 | 99.1 | 98.5 | 97.6 |
| SwiftF0 | **99.6** | 99.2 | 98.7 | 98.0 | 96.9 |
| FCPE (CUDA GPU) | **99.5** | 99.3 | 99.0 | 98.6 | 97.6 |
| Nebula (Rust AVX) | **97.9** | 96.5 | 95.8 | 94.5 | 91.0 |
| Praat | **99.5** | 99.5 | 99.4 | 98.8 | 95.3 |
| SHS | **99.7** | 99.4 | 99.3 | 99.1 | 97.7 |
| RAPT | **98.3** | 96.6 | 94.9 | 92.9 | 88.2 |
| Harvest | **88.3** | 84.9 | 82.3 | 76.7 | 63.6 |
| SWIPE | **97.5** | 96.5 | 95.7 | 93.6 | 90.8 |
| TorchCREPE (CUDA GPU) | 100.0 | **100.0** | 99.9 | 99.8 | 82.9 |
| DIO | **96.9** | 93.9 | 90.4 | 82.5 | 70.5 |

**Pink noise**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB |
|---|---:|---:|---:|---:|---:|
| AstraF0 | **99.6** | 98.7 | 97.5 | 95.6 | 92.2 |
| RMVPE (CUDA GPU) | **99.7** | 99.2 | 98.7 | 97.8 | 95.6 |
| SwiftF0 | **99.6** | 99.0 | 98.5 | 97.6 | 96.7 |
| FCPE (CUDA GPU) | **99.5** | 99.1 | 98.7 | 98.0 | 95.8 |
| Nebula (Rust AVX) | **97.6** | 95.8 | 93.9 | 86.8 | 74.2 |
| Praat | **99.6** | 99.2 | 98.9 | 98.7 | 96.6 |
| SHS | **99.1** | 97.7 | 96.0 | 91.6 | 82.0 |
| RAPT | **98.1** | 96.0 | 94.5 | 90.1 | 87.3 |
| Harvest | **86.1** | 81.7 | 78.2 | 68.8 | 45.4 |
| SWIPE | **96.6** | 95.4 | 93.5 | 91.1 | 84.1 |
| TorchCREPE (CUDA GPU) | **100.0** | 99.8 | 99.7 | 89.5 | 62.1 |
| DIO | **95.9** | 92.1 | 86.4 | 74.0 | 37.9 |

**Competing speech**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB |
|---|---:|---:|---:|---:|---:|
| AstraF0 | **99.3** | 94.1 | 83.9 | 66.0 | 48.2 |
| RMVPE (CUDA GPU) | **98.3** | 92.0 | 85.0 | 74.3 | 62.6 |
| SwiftF0 | **98.8** | 93.4 | 88.5 | 81.6 | 73.8 |
| FCPE (CUDA GPU) | **99.0** | 95.0 | 89.8 | 80.2 | 68.9 |
| Nebula (Rust AVX) | **93.0** | 83.2 | 76.8 | 69.0 | 60.4 |
| Praat | **97.1** | 87.1 | 79.5 | 68.0 | 58.5 |
| SHS | **96.6** | 91.1 | 84.4 | 74.2 | 63.2 |
| RAPT | **95.4** | 82.8 | 71.9 | 60.9 | 52.6 |
| Harvest | **85.0** | 77.2 | 70.0 | 59.5 | 51.0 |
| SWIPE | **92.0** | 85.7 | 81.2 | 71.6 | 62.1 |
| TorchCREPE (CUDA GPU) | **99.5** | 98.3 | 94.5 | 85.9 | 73.1 |
| DIO | **94.6** | 86.3 | 78.8 | 70.2 | 60.6 |

**Instrumental accompaniment**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB |
|---|---:|---:|---:|---:|---:|
| AstraF0 | **99.4** | 97.7 | 94.4 | 84.6 | 61.0 |
| RMVPE (CUDA GPU) | **99.4** | 98.4 | 96.1 | 90.2 | 78.8 |
| SwiftF0 | **96.6** | 78.8 | 62.3 | 44.4 | 28.6 |
| FCPE (CUDA GPU) | **98.8** | 94.7 | 87.1 | 71.4 | 47.2 |
| Nebula (Rust AVX) | **88.5** | 74.3 | 64.8 | 53.9 | 41.6 |
| Praat | **95.4** | 74.6 | 54.7 | 33.8 | 18.2 |
| SHS | **93.5** | 85.8 | 75.0 | 55.2 | 29.6 |
| RAPT | **93.0** | 71.0 | 52.0 | 32.6 | 18.1 |
| Harvest | **80.5** | 69.9 | 59.5 | 43.9 | 26.5 |
| SWIPE | **88.5** | 79.5 | 70.2 | 55.3 | 37.5 |
| TorchCREPE (CUDA GPU) | **99.3** | 97.9 | 94.0 | 76.4 | 34.1 |
| DIO | **91.7** | 81.1 | 68.6 | 51.2 | 32.4 |

### 2.7 Voiced retention under interference (%)

**White noise**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **99.3** | 98.8 | 98.3 | 97.8 | 96.6 | 98.2 |
| RMVPE (CUDA GPU) | **98.8** | 98.0 | 96.9 | 95.2 | 90.7 | 95.9 |
| SwiftF0 | **98.7** | 98.2 | 97.5 | 95.8 | 89.6 | 96.0 |
| FCPE (CUDA GPU) | **96.8** | 94.9 | 94.0 | 91.4 | 82.9 | 92.0 |
| Nebula (Rust AVX) | **93.3** | 89.5 | 85.0 | 76.5 | 59.1 | 80.7 |
| Praat | **97.3** | 83.5 | 63.9 | 32.2 | 5.3 | 56.4 |
| SHS | **91.3** | 80.6 | 66.5 | 41.4 | 11.7 | 58.3 |
| RAPT | **95.7** | 81.7 | 63.6 | 29.5 | 2.6 | 54.6 |
| Harvest | **91.6** | 88.1 | 81.6 | 68.6 | 46.4 | 75.2 |
| SWIPE | **88.0** | 76.5 | 61.7 | 41.1 | 14.4 | 56.3 |
| TorchCREPE (CUDA GPU) | **94.5** | 79.8 | 62.6 | 38.0 | 9.0 | 56.8 |
| DIO | **91.9** | 82.9 | 69.6 | 45.9 | 18.4 | 61.7 |

**Pink noise**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **99.1** | 98.3 | 97.7 | 96.3 | 93.2 | 96.9 |
| RMVPE (CUDA GPU) | **98.4** | 96.8 | 94.8 | 90.3 | 81.1 | 92.3 |
| SwiftF0 | **98.1** | 96.7 | 95.0 | 89.8 | 76.9 | 91.3 |
| FCPE (CUDA GPU) | **96.5** | 95.0 | 92.4 | 86.4 | 70.7 | 88.2 |
| Nebula (Rust AVX) | **90.9** | 83.3 | 73.6 | 58.0 | 38.5 | 68.9 |
| Praat | **98.4** | 89.5 | 76.3 | 53.7 | 20.7 | 67.7 |
| SHS | **92.6** | 85.5 | 76.6 | 60.2 | 33.9 | 69.8 |
| RAPT | **97.2** | 87.9 | 75.2 | 50.7 | 14.7 | 65.1 |
| Harvest | **91.5** | 86.8 | 77.6 | 57.7 | 29.5 | 68.6 |
| SWIPE | **87.8** | 72.2 | 53.8 | 26.7 | 7.0 | 49.5 |
| TorchCREPE (CUDA GPU) | **92.5** | 72.9 | 52.3 | 24.4 | 6.5 | 49.7 |
| DIO | **85.1** | 55.9 | 31.1 | 10.2 | 1.7 | 36.8 |

**Competing speech**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **99.2** | 97.8 | 95.0 | 88.0 | 77.5 | 91.5 |
| RMVPE (CUDA GPU) | **96.6** | 91.3 | 86.8 | 82.9 | 78.8 | 87.3 |
| SwiftF0 | **98.7** | 97.7 | 97.0 | 95.6 | 92.8 | 96.4 |
| FCPE (CUDA GPU) | **96.4** | 89.3 | 83.8 | 79.0 | 76.0 | 84.9 |
| Nebula (Rust AVX) | **94.4** | 90.8 | 88.3 | 86.2 | 83.9 | 88.7 |
| Praat | **98.5** | 93.6 | 89.2 | 83.7 | 78.2 | 88.7 |
| SHS | **96.3** | 92.3 | 89.3 | 85.2 | 82.0 | 89.0 |
| RAPT | **98.9** | 97.8 | 96.6 | 93.5 | 89.3 | 95.2 |
| Harvest | **96.8** | 95.0 | 93.2 | 92.3 | 91.2 | 93.7 |
| SWIPE | **91.3** | 86.3 | 85.2 | 80.6 | 76.1 | 83.9 |
| TorchCREPE (CUDA GPU) | **94.2** | 86.4 | 75.9 | 57.2 | 50.9 | 72.9 |
| DIO | **92.9** | 82.7 | 75.5 | 70.3 | 66.7 | 77.6 |

**Instrumental accompaniment**

| Tracker | +20 dB | +10 dB | +5 dB | +0 dB | -5 dB | Mean |
|---|---:|---:|---:|---:|---:|---:|
| AstraF0 | **99.0** | 98.1 | 97.6 | 97.2 | 96.5 | 97.7 |
| RMVPE (CUDA GPU) | **96.4** | 92.2 | 88.0 | 81.6 | 73.2 | 86.3 |
| SwiftF0 | 98.0 | 97.5 | 97.2 | 97.7 | **98.2** | 97.7 |
| FCPE (CUDA GPU) | **93.9** | 84.6 | 77.7 | 69.9 | 64.3 | 78.1 |
| Nebula (Rust AVX) | **94.7** | 93.0 | 91.5 | 89.4 | 87.4 | 91.2 |
| Praat | **98.3** | 94.1 | 91.1 | 89.5 | 89.6 | 92.5 |
| SHS | **96.5** | 92.7 | 88.3 | 82.1 | 79.1 | 87.7 |
| RAPT | **98.7** | 98.5 | 98.6 | 98.5 | 98.7 | 98.6 |
| Harvest | **96.2** | 93.6 | 88.9 | 82.5 | 79.7 | 88.2 |
| SWIPE | **96.1** | 91.8 | 89.6 | 81.2 | 74.7 | 86.7 |
| TorchCREPE (CUDA GPU) | **93.2** | 84.2 | 71.5 | 56.5 | 47.4 | 70.6 |
| DIO | **93.3** | 83.2 | 72.2 | 60.7 | 51.3 | 72.1 |

## 3. Diagnostics

### 3.1 Operating points and clean control

| Tracker | Family | Fixed operating point | Clean voiced coverage | Clips with ≥1 voiced frame | Clean control E2E@50 |
|---|---:|---:|---:|---:|---:|
| AstraF0 | neural | provider default threshold 0.06 (>), period_weight=0.0; confidence linearly aligned to 16 ms | 60.7% | 99.6% | 100.0 |
| RMVPE (CUDA GPU) | neural | official pitch-benchmark v2.1 RMVPE adapter: E2E0 DeepU-Net+BiGRU, 10 ms native frames, band mask 32.7-1200 Hz, local weighted-average cents decoder, official default aligned-periodicity threshold 0.425 (>=), linear alignment; CUDA float32 forward pass and mel frontend on GPU | 56.9% | 99.2% | 100.0 |
| SwiftF0 | lightweight neural | official pitch-benchmark v2.1 SwiftF0 adapter: SAMPLE_RATE 16 kHz, ONNX CPU threads=1, default aligned-confidence threshold 0.50; linear confidence alignment | 57.6% | 99.6% | 100.0 |
| FCPE (CUDA GPU) | neural | official pitch-benchmark v2.1 FCPE adapter: local_argmax decoder, band mask 32.7-1200 Hz, default aligned-confidence threshold 0.50; CUDA float32 forward pass and mel frontend on GPU; linear confidence alignment | 56.3% | 98.4% | 100.0 |
| Nebula (Rust AVX) | probabilistic DSP | native binary voiced decision (Hz>0); no confidence; nearest-neighbour alignment | 64.7% | 100.0% | 100.0 |
| Praat | signal processing | official default threshold 0.60; Praat autocorrelation defaults | 59.3% | 99.6% | 100.0 |
| SHS | signal processing | official default threshold 0.50 on aligned strength | 63.0% | 100.0% | 100.0 |
| RAPT | signal processing | official default threshold 0.325; voice_bias mapped to -0.6..0.7 | 59.0% | 97.2% | 100.0 |
| Harvest | signal processing | official pitch-benchmark v2.1 wrapper: WORLD Harvest, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz; binary voicing with nearest-neighbour alignment | 75.4% | 100.0% | 100.0 |
| SWIPE | signal processing | official default threshold 0.45; threshold mapped to 0.2..0.5 | 64.8% | 100.0% | 100.0 |
| TorchCREPE (CUDA GPU) | neural | official pitch-benchmark v2.1 TorchCREPE adapter: full-capacity CREPE model, 16 kHz, 16 ms hop, batch_size 256, Viterbi decoder, 32.7-1200 Hz, default aligned-periodicity threshold 0.525; CUDA float32 inference, linear confidence alignment | 42.9% | 70.1% | 100.0 |
| DIO | signal processing | official default threshold 0.475; WORLD DIO + StoneMask | 57.7% | 99.2% | 100.0 |

*Clean control is the identity probe E(x) vs E(x) and is a pipeline sanity check (100% by construction); it is not part of any scored index.*

### 3.2 Error shape across all probes (diagnostic)

*The next table pools diagnostics only across the 9 geometric + 20 interference E2E cells; residual quantiles are clip-macro means. These columns are not the headline score.*

| Tracker | Cond. @50c (%) | Voiced retention (%) | Unvoiced retention (%) | Voicing agreement (%) | Median \|δ\| (c) | P95 \|δ\| (c) | Signed bias (c) | Octave inconsistency (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 92.59 | 96.8 | 86.5 | 93.3 | 41.63 | 197.5 | – | 0.72 |
| RMVPE (CUDA GPU) | 94.94 | 92.4 | 88.3 | 90.8 | 27.27 | 185.0 | – | 0.74 |
| SwiftF0 | 90.44 | 96.1 | 78.3 | 89.5 | 71.91 | 363.0 | – | 0.93 |
| FCPE (CUDA GPU) | 93.50 | 89.2 | 81.7 | 86.7 | 35.57 | 247.0 | – | 1.14 |
| Nebula (Rust AVX) | 86.20 | 86.9 | 79.2 | 84.6 | 96.70 | 384.0 | – | 1.63 |
| Praat | 87.60 | 83.0 | 80.9 | 82.6 | 117.96 | 523.4 | – | 3.03 |
| SHS | 88.75 | 81.8 | 78.6 | 81.0 | 50.88 | 525.1 | – | 1.80 |
| RAPT | 82.62 | 84.1 | 79.0 | 82.6 | 103.64 | 520.2 | – | 4.40 |
| Harvest | 75.60 | 85.6 | 63.6 | 80.9 | 116.49 | 996.9 | – | 1.64 |
| SWIPE | 85.71 | 76.3 | 75.6 | 76.6 | 56.17 | 638.3 | – | 1.80 |
| TorchCREPE (CUDA GPU) | 92.55 | 68.2 | 86.9 | 82.0 | 199.32 | 311.8 | – | 0.28 |
| DIO | 82.03 | 71.6 | 83.8 | 77.0 | 140.49 | 479.7 | – | 1.70 |

### 3.3 Per-corpus PCB Score (%)
| Tracker | APLAWD | AVID | Bach10Synth | FDA | KEELE | OSFGlottis | SVD | SpeechSynth | URMP | Vocadito |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AstraF0 | 91.1 | 92.6 | 90.3 | 92.7 | 92.7 | 93.4 | 90.2 | **95.2** | 87.1 | 94.0 |
| RMVPE (CUDA GPU) | 91.2 | 91.8 | 87.0 | 91.2 | 91.9 | 92.1 | 89.8 | **94.9** | 81.4 | 93.5 |
| SwiftF0 | 86.7 | 88.5 | **93.2** | 88.4 | 88.9 | 89.5 | 87.2 | 92.4 | 90.3 | 92.0 |
| FCPE (CUDA GPU) | 84.7 | 87.7 | 89.9 | 87.4 | 89.2 | 87.9 | 85.2 | **92.2** | 81.3 | 90.1 |
| Nebula (Rust AVX) | 83.0 | 80.8 | 84.7 | 80.4 | 85.5 | 55.7 | 83.4 | **89.3** | 78.3 | 84.4 |
| Praat | 72.3 | 79.2 | 78.6 | 79.8 | 79.9 | **83.7** | 75.7 | 82.7 | 75.9 | 80.4 |
| SHS | 72.9 | 67.0 | **84.5** | 76.3 | 76.3 | 81.7 | 76.2 | 83.0 | 78.4 | 79.9 |
| RAPT | 73.2 | 73.0 | **78.3** | 73.0 | 72.2 | 77.7 | 70.0 | 76.1 | 71.2 | 76.9 |
| Harvest | 76.6 | 64.7 | **81.9** | 59.7 | 69.2 | 69.4 | 72.5 | 71.8 | 73.4 | 76.8 |
| SWIPE | 77.2 | 59.7 | 75.2 | 67.4 | 72.6 | 75.3 | 74.0 | **80.3** | 52.7 | 74.1 |
| TorchCREPE (CUDA GPU) | 68.9 | 62.2 | **86.9** | 45.4 | 60.5 | 57.4 | 75.2 | 78.6 | 78.0 | 82.6 |
| DIO | 73.4 | 61.1 | 73.4 | 55.2 | 70.0 | **73.8** | 71.9 | 70.9 | 67.8 | 70.7 |

### 3.4 Per-corpus geometric vs interference indices (%)
| Tracker | Corpus | GEI (%) | ISI (%) |
|---|---:|---:|---:|
| AstraF0 | APLAWD | 97.1 | 85.1 |
| AstraF0 | AVID | 95.8 | 89.4 |
| AstraF0 | Bach10Synth | 99.5 | 81.1 |
| AstraF0 | FDA | 94.3 | 91.0 |
| AstraF0 | KEELE | 93.8 | 91.6 |
| AstraF0 | OSFGlottis | 96.5 | 90.4 |
| AstraF0 | SVD | 94.7 | 85.6 |
| AstraF0 | SpeechSynth | 98.2 | 92.3 |
| AstraF0 | URMP | 96.1 | 78.1 |
| AstraF0 | Vocadito | 98.9 | 89.1 |
| RMVPE (CUDA GPU) | APLAWD | 98.4 | 83.9 |
| RMVPE (CUDA GPU) | AVID | 95.3 | 88.3 |
| RMVPE (CUDA GPU) | Bach10Synth | 98.6 | 75.5 |
| RMVPE (CUDA GPU) | FDA | 94.3 | 88.1 |
| RMVPE (CUDA GPU) | KEELE | 94.6 | 89.1 |
| RMVPE (CUDA GPU) | OSFGlottis | 94.8 | 89.4 |
| RMVPE (CUDA GPU) | SVD | 94.8 | 84.8 |
| RMVPE (CUDA GPU) | SpeechSynth | 98.1 | 91.6 |
| RMVPE (CUDA GPU) | URMP | 91.5 | 71.2 |
| RMVPE (CUDA GPU) | Vocadito | 98.4 | 88.6 |
| SwiftF0 | APLAWD | 98.1 | 75.2 |
| SwiftF0 | AVID | 96.4 | 80.5 |
| SwiftF0 | Bach10Synth | 99.8 | 86.6 |
| SwiftF0 | FDA | 95.6 | 81.2 |
| SwiftF0 | KEELE | 96.4 | 81.5 |
| SwiftF0 | OSFGlottis | 95.7 | 83.2 |
| SwiftF0 | SVD | 95.9 | 78.5 |
| SwiftF0 | SpeechSynth | 97.6 | 87.2 |
| SwiftF0 | URMP | 96.7 | 83.8 |
| SwiftF0 | Vocadito | 98.6 | 85.4 |
| FCPE (CUDA GPU) | APLAWD | 96.9 | 72.5 |
| FCPE (CUDA GPU) | AVID | 95.0 | 80.5 |
| FCPE (CUDA GPU) | Bach10Synth | 99.7 | 80.1 |
| FCPE (CUDA GPU) | FDA | 94.2 | 80.5 |
| FCPE (CUDA GPU) | KEELE | 95.6 | 82.8 |
| FCPE (CUDA GPU) | OSFGlottis | 93.6 | 82.2 |
| FCPE (CUDA GPU) | SVD | 95.1 | 75.3 |
| FCPE (CUDA GPU) | SpeechSynth | 98.1 | 86.3 |
| FCPE (CUDA GPU) | URMP | 93.8 | 68.8 |
| FCPE (CUDA GPU) | Vocadito | 98.3 | 81.9 |
| Nebula (Rust AVX) | APLAWD | 97.4 | 68.5 |
| Nebula (Rust AVX) | AVID | 95.4 | 66.2 |
| Nebula (Rust AVX) | Bach10Synth | 99.8 | 69.6 |
| Nebula (Rust AVX) | FDA | 95.3 | 65.5 |
| Nebula (Rust AVX) | KEELE | 96.8 | 74.3 |
| Nebula (Rust AVX) | OSFGlottis | 65.2 | 46.3 |
| Nebula (Rust AVX) | SVD | 97.4 | 69.3 |
| Nebula (Rust AVX) | SpeechSynth | 98.3 | 80.3 |
| Nebula (Rust AVX) | URMP | 96.2 | 60.3 |
| Nebula (Rust AVX) | Vocadito | 98.0 | 70.9 |
| Praat | APLAWD | 95.6 | 49.1 |
| Praat | AVID | 95.0 | 63.5 |
| Praat | Bach10Synth | 99.5 | 57.7 |
| Praat | FDA | 94.7 | 64.9 |
| Praat | KEELE | 95.4 | 64.4 |
| Praat | OSFGlottis | 95.5 | 71.9 |
| Praat | SVD | 94.9 | 56.4 |
| Praat | SpeechSynth | 97.9 | 67.6 |
| Praat | URMP | 97.0 | 54.8 |
| Praat | Vocadito | 98.0 | 62.8 |
| SHS | APLAWD | 90.5 | 55.3 |
| SHS | AVID | 80.1 | 54.0 |
| SHS | Bach10Synth | 99.1 | 69.9 |
| SHS | FDA | 87.2 | 65.4 |
| SHS | KEELE | 86.7 | 65.9 |
| SHS | OSFGlottis | 89.0 | 74.4 |
| SHS | SVD | 91.2 | 61.3 |
| SHS | SpeechSynth | 93.6 | 72.3 |
| SHS | URMP | 93.9 | 63.0 |
| SHS | Vocadito | 93.7 | 66.0 |
| RAPT | APLAWD | 93.6 | 52.8 |
| RAPT | AVID | 84.9 | 61.0 |
| RAPT | Bach10Synth | 98.5 | 58.0 |
| RAPT | FDA | 84.4 | 61.6 |
| RAPT | KEELE | 83.6 | 60.7 |
| RAPT | OSFGlottis | 87.4 | 68.0 |
| RAPT | SVD | 85.5 | 54.6 |
| RAPT | SpeechSynth | 89.1 | 63.0 |
| RAPT | URMP | 89.7 | 52.7 |
| RAPT | Vocadito | 93.4 | 60.4 |
| Harvest | APLAWD | 90.8 | 62.4 |
| Harvest | AVID | 79.6 | 49.8 |
| Harvest | Bach10Synth | 99.8 | 64.0 |
| Harvest | FDA | 74.3 | 45.1 |
| Harvest | KEELE | 81.0 | 57.5 |
| Harvest | OSFGlottis | 79.7 | 59.1 |
| Harvest | SVD | 87.5 | 57.5 |
| Harvest | SpeechSynth | 81.2 | 62.4 |
| Harvest | URMP | 93.2 | 53.7 |
| Harvest | Vocadito | 91.7 | 62.0 |
| SWIPE | APLAWD | 96.5 | 58.0 |
| SWIPE | AVID | 72.5 | 46.9 |
| SWIPE | Bach10Synth | 95.0 | 55.5 |
| SWIPE | FDA | 80.3 | 54.5 |
| SWIPE | KEELE | 85.1 | 60.2 |
| SWIPE | OSFGlottis | 83.7 | 67.0 |
| SWIPE | SVD | 90.6 | 57.4 |
| SWIPE | SpeechSynth | 93.2 | 67.3 |
| SWIPE | URMP | 64.7 | 40.7 |
| SWIPE | Vocadito | 88.8 | 59.3 |
| TorchCREPE (CUDA GPU) | APLAWD | 91.2 | 46.7 |
| TorchCREPE (CUDA GPU) | AVID | 68.6 | 55.8 |
| TorchCREPE (CUDA GPU) | Bach10Synth | 99.2 | 74.6 |
| TorchCREPE (CUDA GPU) | FDA | 45.4 | 45.5 |
| TorchCREPE (CUDA GPU) | KEELE | 68.9 | 52.1 |
| TorchCREPE (CUDA GPU) | OSFGlottis | 50.8 | 63.9 |
| TorchCREPE (CUDA GPU) | SVD | 94.5 | 55.9 |
| TorchCREPE (CUDA GPU) | SpeechSynth | 96.8 | 60.4 |
| TorchCREPE (CUDA GPU) | URMP | 94.9 | 61.1 |
| TorchCREPE (CUDA GPU) | Vocadito | 95.5 | 69.8 |
| DIO | APLAWD | 93.4 | 53.3 |
| DIO | AVID | 79.4 | 42.8 |
| DIO | Bach10Synth | 98.0 | 48.8 |
| DIO | FDA | 74.5 | 36.0 |
| DIO | KEELE | 83.5 | 56.6 |
| DIO | OSFGlottis | 87.2 | 60.4 |
| DIO | SVD | 87.1 | 56.6 |
| DIO | SpeechSynth | 89.3 | 52.5 |
| DIO | URMP | 88.2 | 47.4 |
| DIO | Vocadito | 90.3 | 51.2 |

### 3.5 Range exclusions and clips

| Tracker | Max range-excluded % of baseline voiced (any probe) | Worst probe | Clean in-domain voiced frames |
|---|---:|---:|---:|
| AstraF0 | 0.33% | rate +4 st | 60102 |
| RMVPE (CUDA GPU) | 0.00% | rate +4 st | 56380 |
| SwiftF0 | 0.14% | rate +4 st | 57138 |
| FCPE (CUDA GPU) | 0.07% | rate +4 st | 55864 |
| Nebula (Rust AVX) | 0.00% | rate +4 st | 64182 |
| Praat | 0.49% | rate +4 st | 58800 |
| SHS | 1.40% | rate +4 st | 62365 |
| RAPT | 0.08% | rate +4 st | 58524 |
| Harvest | 0.48% | rate -4 st | 74772 |
| SWIPE | 3.24% | rate +4 st | 64260 |
| TorchCREPE (CUDA GPU) | 0.79% | rate -4 st | 42536 |
| DIO | 0.18% | rate +4 st | 57225 |

Frames whose clean trajectory, after applying the probe's exact rate factor, falls outside the common pitch domain 32.7–1200 Hz are excluded from the rate denominator; the table shows the maximum exclusion. This is the only source of a reduced denominator; no clip is removed.

## 4. Statistical analysis

- **Bootstrap**: 20,000 paired cluster-bootstrap replicates, resampling source clips with replacement within each of the 10 corpora; the same draws are used for every tracker and every condition (common random numbers). Confidence intervals are 2.5–97.5 percentiles of the replicate distribution of each index.
- **Pairwise dominance**: for every pair of trackers the bootstrap distribution of the index difference is studentised; the critical value is the 95th percentile of the maximum absolute studentised difference across all pairs (single-step max-|t| adjustment, family-wise α=0.05). Intervals excluding zero are reported as significant; ties or unresolved differences are left as undetermined.

### 4.1 PCB Score pairwise comparison

| Pair | Δ (pp) | 95% simultaneous interval (pp) | Significant | Verdict |
|---|---:|---:|---|---|
| AstraF0 − RMVPE (CUDA GPU) | +1.46 | [+0.91, +2.01] | yes | first better |
| AstraF0 − SwiftF0 | +2.21 | [+1.58, +2.85] | yes | first better |
| AstraF0 − FCPE (CUDA GPU) | +4.36 | [+3.30, +5.43] | yes | first better |
| AstraF0 − Nebula (Rust AVX) | +11.38 | [+9.93, +12.84] | yes | first better |
| AstraF0 − Praat | +13.10 | [+12.37, +13.83] | yes | first better |
| AstraF0 − SHS | +14.31 | [+13.08, +15.53] | yes | first better |
| AstraF0 − RAPT | +17.78 | [+16.79, +18.78] | yes | first better |
| AstraF0 − Harvest | +20.33 | [+19.00, +21.65] | yes | first better |
| AstraF0 − SWIPE | +21.08 | [+19.68, +22.48] | yes | first better |
| AstraF0 − TorchCREPE (CUDA GPU) | +22.36 | [+17.32, +27.39] | yes | first better |
| AstraF0 − DIO | +23.12 | [+21.72, +24.52] | yes | first better |
| RMVPE (CUDA GPU) − SwiftF0 | +0.75 | [-0.02, +1.53] | no | undetermined |
| RMVPE (CUDA GPU) − FCPE (CUDA GPU) | +2.90 | [+1.88, +3.92] | yes | first better |
| RMVPE (CUDA GPU) − Nebula (Rust AVX) | +9.92 | [+8.43, +11.41] | yes | first better |
| RMVPE (CUDA GPU) − Praat | +11.64 | [+10.77, +12.50] | yes | first better |
| RMVPE (CUDA GPU) − SHS | +12.84 | [+11.50, +14.19] | yes | first better |
| RMVPE (CUDA GPU) − RAPT | +16.32 | [+15.32, +17.33] | yes | first better |
| RMVPE (CUDA GPU) − Harvest | +18.86 | [+17.44, +20.29] | yes | first better |
| RMVPE (CUDA GPU) − SWIPE | +19.62 | [+18.22, +21.01] | yes | first better |
| RMVPE (CUDA GPU) − TorchCREPE (CUDA GPU) | +20.89 | [+15.89, +25.90] | yes | first better |
| RMVPE (CUDA GPU) − DIO | +21.65 | [+20.15, +23.16] | yes | first better |
| SwiftF0 − FCPE (CUDA GPU) | +2.15 | [+1.22, +3.08] | yes | first better |
| SwiftF0 − Nebula (Rust AVX) | +9.17 | [+7.54, +10.80] | yes | first better |
| SwiftF0 − Praat | +10.88 | [+10.06, +11.71] | yes | first better |
| SwiftF0 − SHS | +12.09 | [+10.81, +13.37] | yes | first better |
| SwiftF0 − RAPT | +15.57 | [+14.47, +16.67] | yes | first better |
| SwiftF0 − Harvest | +18.11 | [+16.80, +19.42] | yes | first better |
| SwiftF0 − SWIPE | +18.86 | [+17.43, +20.30] | yes | first better |
| SwiftF0 − TorchCREPE (CUDA GPU) | +20.14 | [+15.10, +25.18] | yes | first better |
| SwiftF0 − DIO | +20.90 | [+19.51, +22.30] | yes | first better |
| FCPE (CUDA GPU) − Nebula (Rust AVX) | +7.02 | [+5.17, +8.87] | yes | first better |
| FCPE (CUDA GPU) − Praat | +8.73 | [+7.58, +9.89] | yes | first better |
| FCPE (CUDA GPU) − SHS | +9.94 | [+8.38, +11.51] | yes | first better |
| FCPE (CUDA GPU) − RAPT | +13.42 | [+12.24, +14.60] | yes | first better |
| FCPE (CUDA GPU) − Harvest | +15.96 | [+14.44, +17.49] | yes | first better |
| FCPE (CUDA GPU) − SWIPE | +16.71 | [+15.18, +18.24] | yes | first better |
| FCPE (CUDA GPU) − TorchCREPE (CUDA GPU) | +17.99 | [+12.97, +23.01] | yes | first better |
| FCPE (CUDA GPU) − DIO | +18.75 | [+17.01, +20.49] | yes | first better |
| Nebula (Rust AVX) − Praat | +1.71 | [+0.17, +3.26] | yes | first better |
| Nebula (Rust AVX) − SHS | +2.92 | [+1.24, +4.60] | yes | first better |
| Nebula (Rust AVX) − RAPT | +6.40 | [+4.80, +8.00] | yes | first better |
| Nebula (Rust AVX) − Harvest | +8.94 | [+7.31, +10.58] | yes | first better |
| Nebula (Rust AVX) − SWIPE | +9.69 | [+7.99, +11.40] | yes | first better |
| Nebula (Rust AVX) − TorchCREPE (CUDA GPU) | +10.97 | [+5.66, +16.29] | yes | first better |
| Nebula (Rust AVX) − DIO | +11.73 | [+9.99, +13.48] | yes | first better |
| Praat − SHS | +1.21 | [+0.11, +2.31] | yes | first better |
| Praat − RAPT | +4.69 | [+3.78, +5.59] | yes | first better |
| Praat − Harvest | +7.23 | [+5.85, +8.61] | yes | first better |
| Praat − SWIPE | +7.98 | [+6.60, +9.36] | yes | first better |
| Praat − TorchCREPE (CUDA GPU) | +9.26 | [+4.32, +14.20] | yes | first better |
| Praat − DIO | +10.02 | [+8.50, +11.54] | yes | first better |
| SHS − RAPT | +3.48 | [+2.11, +4.85] | yes | first better |
| SHS − Harvest | +6.02 | [+4.69, +7.36] | yes | first better |
| SHS − SWIPE | +6.77 | [+5.35, +8.19] | yes | first better |
| SHS − TorchCREPE (CUDA GPU) | +8.05 | [+3.15, +12.95] | yes | first better |
| SHS − DIO | +8.81 | [+7.31, +10.32] | yes | first better |
| RAPT − Harvest | +2.54 | [+1.11, +3.97] | yes | first better |
| RAPT − SWIPE | +3.29 | [+1.89, +4.70] | yes | first better |
| RAPT − TorchCREPE (CUDA GPU) | +4.57 | [-0.41, +9.55] | no | undetermined |
| RAPT − DIO | +5.33 | [+3.72, +6.95] | yes | first better |
| Harvest − SWIPE | +0.75 | [-0.71, +2.21] | no | undetermined |
| Harvest − TorchCREPE (CUDA GPU) | +2.03 | [-3.20, +7.26] | no | undetermined |
| Harvest − DIO | +2.79 | [+1.27, +4.31] | yes | first better |
| SWIPE − TorchCREPE (CUDA GPU) | +1.28 | [-3.67, +6.22] | no | undetermined |
| SWIPE − DIO | +2.04 | [+0.48, +3.60] | yes | first better |
| TorchCREPE (CUDA GPU) − DIO | +0.76 | [-4.39, +5.91] | no | undetermined |

### 4.2 Dominance summary per index

| Tracker | PCB beats / loses to / undetermined | GEI beats / loses to / undetermined | ISI beats / loses to / undetermined |
|---|---:|---:|---:|
| AstraF0 | 11 / 0 / 0 | 7 / 1 / 3 | 11 / 0 / 0 |
| RMVPE (CUDA GPU) | 9 / 1 / 1 | 7 / 1 / 3 | 10 / 1 / 0 |
| SwiftF0 | 9 / 1 / 1 | 11 / 0 / 0 | 9 / 2 / 0 |
| FCPE (CUDA GPU) | 8 / 3 / 0 | 7 / 1 / 3 | 8 / 3 / 0 |
| Nebula (Rust AVX) | 7 / 4 / 0 | 6 / 5 / 0 | 7 / 4 / 0 |
| Praat | 6 / 5 / 0 | 7 / 1 / 3 | 4 / 6 / 1 |
| SHS | 5 / 6 / 0 | 4 / 6 / 1 | 6 / 5 / 0 |
| RAPT | 3 / 7 / 1 | 4 / 6 / 1 | 3 / 7 / 1 |
| Harvest | 1 / 8 / 2 | 0 / 8 / 3 | 1 / 8 / 2 |
| SWIPE | 1 / 8 / 2 | 0 / 9 / 2 | 1 / 8 / 2 |
| TorchCREPE (CUDA GPU) | 0 / 7 / 4 | 0 / 8 / 3 | 1 / 6 / 4 |
| DIO | 0 / 10 / 1 | 1 / 8 / 2 | 0 / 11 / 0 |

*Values count other trackers; full pairwise table is in `results/tables/pairwise.csv`.*

## 5. Method

### 5.1 Source data

- **Dataset**: clean test split `test/audio/identity` of lars76/pitch-benchmark v2.1 (`eval.tar`), 251 FLAC clips across 10 corpora, 1638.3 s (27.3 min), 16 kHz mono. The official dataset is licensed CC BY-NC-SA 4.0 for research use. PCB stores only a manifest of relative paths, SHA-256 hashes and durations; it does not redistribute the audio.
- **Manifest digest**: `9291909b5586f2f580835009aa671e9ecec2f5eee93efc613cd042cad945e361`.
- **No reference annotations are used for any score**: no pitch or voiced labels are loaded by the consistency runner or scorer.

| Corpus | Test clips | Audio (s) | Mean clip length (s) |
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

### 5.2 Trackers and fixed operating points

| Tracker | Family | Release / source | Operating point | Implementation notes |
|---|---:|---:|---:|---:|
| AstraF0 | neural | KdaiP/AstraF0 main f1b4d62 | provider default threshold 0.06 (>), period_weight=0.0; confidence linearly aligned to 16 ms | local upstream snapshot; weights astraf0.pt |
| RMVPE (CUDA GPU) | neural | lj1995 RMVPE rmvpe.pt (SHA-256 6d62215f...c4ec193) | official pitch-benchmark v2.1 RMVPE adapter: E2E0 DeepU-Net+BiGRU, 10 ms native frames, band mask 32.7-1200 Hz, local weighted-average cents decoder, official default aligned-periodicity threshold 0.425 (>=), linear alignment; CUDA float32 forward pass and mel frontend on GPU | algorithms.rmvpe.E2E0 loaded from the official checkpoint on NVIDIA GeForce RTX 3070 Laptop GPU (CUDA 12.6, PyTorch 2.6.0+cu126) |
| SwiftF0 | lightweight neural | swift-f0 0.3.0 (ONNX Runtime 1.32.0) | official pitch-benchmark v2.1 SwiftF0 adapter: SAMPLE_RATE 16 kHz, ONNX CPU threads=1, default aligned-confidence threshold 0.50; linear confidence alignment | swift_f0.SwiftF0 CPU detect with the package's bundled model.onnx |
| FCPE (CUDA GPU) | neural | torchfcpe 0.0.4 bundled fcpe_c_v001.pt | official pitch-benchmark v2.1 FCPE adapter: local_argmax decoder, band mask 32.7-1200 Hz, default aligned-confidence threshold 0.50; CUDA float32 forward pass and mel frontend on GPU; linear confidence alignment | torchfcpe.spawn_bundled_infer_model on NVIDIA GeForce RTX 3070 Laptop GPU (CUDA 12.6, PyTorch 2.6.0+cu126) |
| Nebula (Rust AVX) | probabilistic DSP | nebula-win-x64-avx | native binary voiced decision (Hz>0); no confidence; nearest-neighbour alignment | user-provided Rust AVX DLL, nebula_track at hop_ms=5.0 |
| Praat | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.60; Praat autocorrelation defaults | parselmouth Sound.to_pitch, 16 kHz, floor 32.7 Hz, ceiling 1200 Hz |
| SHS | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.50 on aligned strength | parselmouth Sound.to_pitch_shs, 16 kHz, 32.7-1200 Hz |
| RAPT | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.325; voice_bias mapped to -0.6..0.7 | SPro/PySPTK RAPT at 16 kHz, 32.7-1200 Hz |
| Harvest | signal processing | official pitch-benchmark v2.1 wrapper | official pitch-benchmark v2.1 wrapper: WORLD Harvest, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz; binary voicing with nearest-neighbour alignment | pyworld.harvest on CPU, 16 kHz mono; no threshold tuning |
| SWIPE | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.45; threshold mapped to 0.2..0.5 | SPro/PySPTK SWIPE at 16 kHz, 32.7-1200 Hz |
| TorchCREPE (CUDA GPU) | neural | torchcrepe 0.0.24 bundled full.pth (SHA-256 13322560...3539986) | official pitch-benchmark v2.1 TorchCREPE adapter: full-capacity CREPE model, 16 kHz, 16 ms hop, batch_size 256, Viterbi decoder, 32.7-1200 Hz, default aligned-periodicity threshold 0.525; CUDA float32 inference, linear confidence alignment | torchcrepe.predict(device='cuda:0', batch_size=256, pad=True) on NVIDIA GeForce RTX 3070 Laptop GPU (CUDA 12.6, PyTorch 2.6.0+cu126); official wrapper semantics with inference moved from CPU to GPU |
| DIO | signal processing | official pitch-benchmark v2.1 wrapper | official default threshold 0.475; WORLD DIO + StoneMask | pyworld DIO + StoneMask, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz |

Classical trackers are the unmodified official pitch-benchmark v2.1 wrappers configured with the union search range 32.7–1200 Hz and official default confidence thresholds. Neural outputs are aligned to the shared 16 ms grid with the official linear-in-cents pitch / linear confidence rule (nearest-neighbour for Nebula's binary voicing flag) and clipped to the same 32.7–1200 Hz domain. No per-condition threshold tuning is performed. The default thresholds are fixed a priori from provider/official defaults; none is selected using the consistency score.

### 5.3 Probe definitions

| Probe family | Definition | Expected relation on baseline trajectory |
|---|---|---|
| Rate shift $R_r$ | Direct band-limited polyphase resampling (scipy.signal.resample_poly, float64), playback rate $r=2^{s/12}$ approximated by a rational $p/q$; $s\in\{-4,-2,-1,+1,+2,+4\}$ semitones | $f_{R_r x}(t/r)=r f_x(t)$, voicing unchanged, duration $1/r$ |
| Reversal $J$ | Exact sample reversal $Jx[n]=x[N-1-n]$ | $f_{Jx}(t)=f_x(T_{\rm rev}-t)$, $T_{\rm rev}=(N-1)/f_s$ |
| Reversal×rate $R_rJ$ | Reverse exact, then direct resample ($s\in\{-2,+2\}$) | $f_{R_rJx}(t/r)=r f_x(T_{\rm rev}-t)$ |
| White / pink noise | Additive synthetic noise at TBR levels | target F0 unchanged; stability vs own clean output |
| Competing speech | Single real speech donor from a different official speech corpus | same |
| Instrumental accompaniment | RMS-equal sum of two real instrumental recordings (Bach10Synth + URMP) | same |

All probes use 16 kHz mono audio and an additive interference definition $20\log_{10}(\mathrm{rms}(x)/\mathrm{rms}(\alpha b))=\mathrm{TBR}$ over the whole clip. Interference TBR values are +20, +10, +5, 0, −5 dB. The same per-clip noise seed or donor crop is reused across TBR levels (paired dose–response). A global peak-guard gain is applied to the mixture only when needed to stay below 0.999 full scale. Direct resampling changes pitch, tempo, formants and vibrato rate together (tape/chipmunk effect); this is deliberate (no WSOLA/phase-vocoder artefacts) and is an out-of-distribution stress axis, not a model of natural singing. Reversal creates non-physiological time-reversed phonation; it is a diagnostic of temporal equivariance, especially for causal/streaming systems, not a naturalness claim.

### 5.4 Metrics

For clean frame times $t_j=0.016j$ s inside the 100 ms edge guard:

- Baseline expected pitch at $t$: $f_x(t)$ forward, $f_x(T_{\rm rev}-t)$ for reversed probes, multiplied by the exact rational rate $r$; expected voicing is the baseline voicing at the mapped time. Trajectories are sampled with the official rule: log-frequency linear interpolation between voiced neighbours, otherwise nearest voiced frame, 0 if nearest is unvoiced.
- Probe output is queried at $t/r$. Only baseline voiced frames whose expected pitch lies inside [32.7, 1200] Hz contribute to the primary denominator $N_{\rm ref}$. Frames where the expected pitch is outside this shared domain are excluded and reported as range-excluded.
- Residual $\delta=1200\log_2(f_{\rm aug}/(r f_{\rm clean}))$ in cents; a frame is pitch-consistent if $|\delta|<50$. **E2E@50** = $100\cdot N(\text{baseline voiced, probe voiced, }|\delta|<50)/N_{\rm ref}$. A voiced dropout always counts as failure.
- Secondary diagnostics: conditional agreement among jointly voiced frames; voiced retention; unvoiced retention and false activation; voicing agreement; clip-macro median/p90/p95 |δ|, mean absolute and signed cent error; octave-inconsistency rate (δ in [1100,1300] up or [−1300,−1100] down).
- **Indices**: GEI = mean E2E@50 over 9 geometric conditions; ISI = mean over 20 interference cells; PCB Score = (GEI+ISI)/2. Within each condition, frame counts are pooled per corpus and the ten corpora are averaged equally, matching the official benchmark's equal-corpus macro convention. Consequently all analyses are paired on the same source clips, conditions and corpora for every tracker.

### 5.5 Interference donor construction

- **White noise**: standard normal draws from NumPy PCG64, mean-centred, unit RMS.
- **Pink noise**: white Gaussian input multiplied in the frequency domain by $1/\sqrt{f}$ (PSD $\propto1/f$), DC zeroed, inverse FFT, mean-centred, unit RMS.
- **Competing speech**: candidates are all clean test clips from AVID, APLAWD, FDA, KEELE, OSFGlottis and SVD except clips from the target's own corpus; a donor at least as long as the target is chosen by a PCG64 RNG seeded from the target key's SHA-256 digest, and a random contiguous crop of target length is taken. If no long donor exists, a cyclic tiling with 20 ms raised-cosine joins is used.
- **Instrumental accompaniment**: one donor from Bach10Synth and one from URMP (excluding the target clip if it belongs to that corpus), same selection/crop rule, each normalised to unit RMS and summed; the two-line bed is normalised to unit RMS before TBR scaling.
- Exact seeds, donors, crops and levels are deterministic functions of the manifest key, interference type and code version; all public code is in `pcb/transforms.py`.

### 5.6 Failure handling and reproducibility

- All 12 evaluated trackers completed all 30 cells (clean control + 29 probes) with zero clip errors; each of the 251 source clips is scored against its own clean baseline in every probe.
- Result cells are written atomically as JSON; runs resume from completed cells. Commands are provided in `scripts/run_full.ps1` and `README.md`; Python/library versions are recorded in `environment.json`.
- Unit tests cover frequency scaling, exact reversal, deterministic unit-RMS noise beds, TBR calibration, metric algebra, analytic equivariance and zero-residual cases; results in `tests/`.

### 5.7 Limitations and responsible interpretation

1. **Consistency is not accuracy.** A tracker can be systematically biased or output a constant pitch and be perfectly self-consistent. PCB deliberately does not use labels; clean voiced coverage, non-degenerate activity and the companion accuracy benchmark are needed to interpret consistency.
2. **Interference axis is stability, not ground truth.** The clean reference is the tracker's own output; changes under interference may reflect either genuine failure to track the target or sensitivity to unmasked information. Low TBR (≤0 dB) makes the target non-dominant or inaudible; curves should be read by level, not only as a single averaged index.
3. **Resampling is not realistic natural pitch change.** It couples F0, tempo, formants and vibrato rate and is deliberately a simple analytic covariate shift; direct resampling avoids WSOLA/phase-vocoder F0 artefacts but is not an ecologically natural singing corpus. Reversed speech is likewise a stress test.
4. **Fixed operating points.** Results describe the published provider/official defaults with the common 32.7–1200 Hz domain and 16 kHz grid. Re-tuning thresholds, changing pitch range, or using GPU/streaming variants can change consistency; this benchmark does not measure those degrees of freedom.
5. **Intrinsic degeneracy guard.** All-unvoiced trackers have an empty primary denominator and are reported as undefined/degenerate (not ranked). Constant-pitch trackers can pass reversal but fail rate scaling. PCB does not claim to detect every stable bias; always inspect clean activity coverage.
6. **CIs refer to the fixed ten corpora and their clips.** The cluster bootstrap accounts for within-clip correlation of the 29 probes but does not model speaker-population uncertainty or corpus-selection uncertainty.

## 6. Reproducibility

```powershell
$root = '...\pitch_consistency_benchmark'
$env:PYTHONPATH = $root
python -m pcb manifest --root $root
python -m pcb run --root $root --workers 6
python -m pcb score --root $root
python -m pcb report --root $root
python -m pytest -q tests
```

**Artifacts**: `results/cells/<tracker>/<condition>.json` (per-clip counts and diagnostics), `results/baselines/` (frozen clean outputs), `results/summary.json`, `results/tables/*.csv`, `reports/figures/*.png|svg`, `data/source_manifest.json` (including its embedded `design` block).

**Citation / attribution**: If you use this benchmark, cite the source corpus lars76/pitch-benchmark v2.1 and the trackers' original publications. The PCB code is released under the MIT License; the original audio dataset retains its own license and is not redistributed here.

---

## Appendix A. Full per-condition table (all 29 probes, E2E@50 %)

| Condition | AstraF0 | RMVPE (CUDA GPU) | SwiftF0 | FCPE (CUDA GPU) | Nebula (Rust AVX) | Praat | SHS | RAPT | Harvest | SWIPE | TorchCREPE (CUDA GPU) | DIO |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rate -4 st | **97.8** | 95.5 | 96.7 | 96.0 | 93.5 | 94.8 | 89.7 | 89.8 | 87.0 | 84.1 | 81.3 | 88.4 |
| rate -2 st | **97.7** | 96.9 | 97.0 | 96.4 | 93.9 | 95.6 | 89.6 | 90.2 | 87.1 | 85.2 | 87.2 | 89.0 |
| rate -1 st | **97.7** | 97.0 | 97.2 | 96.6 | 94.5 | 96.7 | 90.9 | 90.2 | 86.8 | 85.4 | 90.4 | 88.4 |
| rate +1 st | **97.8** | 97.0 | 97.0 | 96.5 | 94.4 | 97.0 | 91.6 | 89.5 | 84.7 | 85.2 | 89.4 | 86.1 |
| rate +2 st | **97.8** | 97.0 | 97.1 | 96.8 | 93.4 | 96.6 | 88.5 | 88.8 | 84.4 | 85.2 | 77.8 | 84.2 |
| rate +4 st | **97.1** | 95.6 | 96.3 | 95.8 | 92.1 | 95.6 | 89.5 | 87.3 | 82.3 | 84.7 | 69.1 | 80.6 |
| reversal | 94.7 | 95.2 | **99.1** | 96.3 | 97.4 | 99.1 | 97.7 | 89.4 | 88.7 | 90.1 | 78.7 | 94.5 |
| reverse + -2 st | 94.0 | 94.3 | **96.8** | 94.8 | 93.7 | 95.6 | 89.1 | 88.4 | 86.7 | 84.0 | 78.2 | 88.6 |
| reverse + +2 st | 93.8 | 94.4 | **96.7** | 95.0 | 93.0 | 96.2 | 88.0 | 87.5 | 85.0 | 81.4 | 72.9 | 83.9 |
| White noise @ +20 dB TBR | **99.1** | 98.5 | 98.3 | 96.3 | 91.6 | 96.8 | 91.0 | 94.1 | 81.2 | 85.8 | 94.5 | 89.1 |
| White noise @ +10 dB TBR | **98.2** | 97.5 | 97.4 | 94.3 | 86.5 | 83.0 | 80.1 | 78.9 | 75.0 | 74.0 | 79.8 | 77.9 |
| White noise @ +5 dB TBR | **97.1** | 96.0 | 96.2 | 93.1 | 81.6 | 63.5 | 66.0 | 60.3 | 67.2 | 59.3 | 62.6 | 63.0 |
| White noise @ +0 dB TBR | **95.3** | 93.8 | 93.9 | 90.2 | 72.4 | 31.8 | 41.0 | 27.6 | 52.7 | 38.8 | 37.9 | 38.0 |
| White noise @ -5 dB TBR | **91.9** | 88.5 | 86.9 | 81.0 | 53.9 | 5.1 | 11.4 | 2.5 | 30.2 | 13.1 | 9.0 | 13.2 |
| Pink noise @ +20 dB TBR | **98.7** | 98.1 | 97.7 | 96.0 | 88.8 | 98.0 | 91.7 | 95.3 | 79.1 | 84.9 | 92.4 | 81.7 |
| Pink noise @ +10 dB TBR | **97.1** | 96.0 | 95.7 | 94.1 | 79.9 | 88.9 | 83.5 | 84.4 | 71.2 | 68.9 | 72.8 | 51.4 |
| Pink noise @ +5 dB TBR | **95.2** | 93.6 | 93.5 | 91.2 | 69.1 | 75.5 | 73.6 | 71.1 | 60.8 | 50.5 | 52.2 | 26.8 |
| Pink noise @ +0 dB TBR | **92.1** | 88.3 | 87.6 | 84.7 | 50.7 | 53.0 | 55.3 | 45.9 | 39.8 | 24.3 | 24.3 | 7.8 |
| Pink noise @ -5 dB TBR | **86.0** | 77.7 | 74.3 | 67.7 | 28.4 | 20.0 | 28.1 | 13.0 | 13.9 | 5.8 | 6.4 | 0.9 |
| Competing speech @ +20 dB TBR | **98.5** | 95.1 | 97.5 | 95.4 | 88.1 | 95.7 | 93.1 | 94.4 | 82.5 | 84.3 | 93.7 | 88.0 |
| Competing speech @ +10 dB TBR | **92.1** | 84.5 | 91.2 | 84.8 | 75.8 | 81.5 | 84.3 | 81.0 | 73.5 | 74.5 | 84.9 | 71.7 |
| Competing speech @ +5 dB TBR | 80.2 | 74.4 | **85.9** | 75.3 | 68.0 | 70.9 | 75.5 | 69.4 | 65.4 | 69.3 | 71.7 | 59.8 |
| Competing speech @ +0 dB TBR | 59.0 | 62.1 | **78.0** | 63.5 | 59.7 | 57.1 | 63.5 | 57.1 | 55.0 | 57.9 | 49.1 | 49.5 |
| Competing speech @ -5 dB TBR | 38.4 | 50.0 | **68.7** | 52.7 | 51.0 | 46.2 | 52.1 | 47.3 | 46.6 | 47.5 | 36.9 | 40.6 |
| Instrumental accompaniment @ +20 dB TBR | **98.4** | 95.9 | 94.7 | 92.7 | 84.0 | 93.8 | 90.2 | 91.8 | 77.5 | 85.1 | 92.6 | 85.7 |
| Instrumental accompaniment @ +10 dB TBR | **95.9** | 90.8 | 76.8 | 80.3 | 69.2 | 70.0 | 79.6 | 69.9 | 65.4 | 73.2 | 82.4 | 67.7 |
| Instrumental accompaniment @ +5 dB TBR | **92.3** | 85.1 | 60.6 | 68.0 | 59.3 | 49.4 | 66.3 | 51.2 | 52.8 | 63.0 | 67.2 | 49.8 |
| Instrumental accompaniment @ +0 dB TBR | **82.4** | 75.3 | 43.4 | 50.3 | 48.1 | 29.8 | 45.4 | 32.1 | 36.1 | 45.1 | 43.4 | 31.5 |
| Instrumental accompaniment @ -5 dB TBR | 59.1 | **59.8** | 28.1 | 30.3 | 36.1 | 16.2 | 23.4 | 17.9 | 21.1 | 27.9 | 17.7 | 16.8 |

## Appendix B. Full per-condition conditional pitch agreement @50c (%)

| Condition | AstraF0 | RMVPE (CUDA GPU) | SwiftF0 | FCPE (CUDA GPU) | Nebula (Rust AVX) | Praat | SHS | RAPT | Harvest | SWIPE | TorchCREPE (CUDA GPU) | DIO |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rate -4 st | 99.04 | 99.32 | 99.13 | 99.44 | 96.51 | 98.13 | 95.29 | 92.12 | 92.32 | 91.92 | **99.83** | 94.12 |
| rate -2 st | 98.98 | 99.48 | 99.21 | 99.59 | 96.52 | 98.64 | 95.40 | 92.17 | 91.70 | 92.06 | **99.84** | 93.63 |
| rate -1 st | 99.17 | 99.62 | 99.18 | 99.62 | 96.94 | 98.88 | 95.91 | 92.29 | 91.40 | 92.45 | **99.84** | 93.19 |
| rate +1 st | 99.16 | 99.41 | 99.09 | 99.50 | 96.70 | 98.78 | 96.35 | 91.68 | 89.43 | 92.36 | **99.71** | 93.04 |
| rate +2 st | 99.07 | 99.35 | 99.08 | 99.38 | 96.26 | 98.58 | 95.66 | 91.31 | 88.78 | 91.62 | **99.56** | 92.97 |
| rate +4 st | 98.67 | 98.63 | 98.63 | 99.00 | 96.12 | 97.75 | 95.63 | 90.35 | 86.51 | 90.87 | **99.59** | 92.61 |
| reversal | 96.25 | 99.02 | 99.74 | 99.51 | 98.54 | **99.83** | 98.95 | 94.05 | 92.16 | 95.17 | 99.78 | 97.33 |
| reverse + -2 st | 95.85 | 98.93 | 99.20 | 99.19 | 96.58 | 98.71 | 95.05 | 92.59 | 91.50 | 91.26 | **99.79** | 93.54 |
| reverse + +2 st | 95.91 | 98.66 | 98.93 | 98.99 | 96.29 | 98.59 | 95.47 | 92.07 | 89.39 | 89.60 | **99.30** | 92.78 |
| White noise @ +20 dB TBR | 99.79 | 99.70 | 99.65 | 99.55 | 97.90 | 99.48 | 99.67 | 98.34 | 88.29 | 97.47 | **99.99** | 96.90 |
| White noise @ +10 dB TBR | 99.44 | 99.52 | 99.21 | 99.29 | 96.49 | 99.47 | 99.38 | 96.59 | 84.91 | 96.47 | **99.99** | 93.86 |
| White noise @ +5 dB TBR | 98.75 | 99.11 | 98.67 | 99.02 | 95.82 | 99.42 | 99.26 | 94.85 | 82.35 | 95.69 | **99.92** | 90.45 |
| White noise @ +0 dB TBR | 97.49 | 98.55 | 98.03 | 98.65 | 94.48 | 98.80 | 99.11 | 92.90 | 76.73 | 93.64 | **99.81** | 82.49 |
| White noise @ -5 dB TBR | 95.13 | 97.60 | 96.94 | 97.57 | 90.97 | 95.28 | **97.65** | 88.22 | 63.57 | 90.79 | 82.87 | 70.49 |
| Pink noise @ +20 dB TBR | 99.62 | 99.67 | 99.58 | 99.47 | 97.59 | 99.56 | 99.09 | 98.08 | 86.15 | 96.62 | **99.98** | 95.90 |
| Pink noise @ +10 dB TBR | 98.72 | 99.23 | 99.01 | 99.11 | 95.83 | 99.24 | 97.67 | 96.03 | 81.70 | 95.40 | **99.83** | 92.05 |
| Pink noise @ +5 dB TBR | 97.49 | 98.72 | 98.48 | 98.72 | 93.86 | 98.88 | 95.98 | 94.46 | 78.17 | 93.46 | **99.73** | 86.43 |
| Pink noise @ +0 dB TBR | 95.61 | 97.83 | 97.59 | 97.98 | 86.82 | **98.74** | 91.62 | 90.13 | 68.80 | 91.08 | 89.51 | 73.98 |
| Pink noise @ -5 dB TBR | 92.20 | 95.64 | **96.66** | 95.79 | 74.15 | 96.64 | 81.99 | 87.32 | 45.36 | 84.14 | 62.08 | 37.87 |
| Competing speech @ +20 dB TBR | 99.28 | 98.32 | 98.79 | 98.97 | 92.99 | 97.15 | 96.56 | 95.44 | 85.03 | 92.01 | **99.55** | 94.56 |
| Competing speech @ +10 dB TBR | 94.13 | 92.04 | 93.42 | 95.01 | 83.17 | 87.10 | 91.14 | 82.82 | 77.24 | 85.74 | **98.27** | 86.30 |
| Competing speech @ +5 dB TBR | 83.95 | 85.04 | 88.49 | 89.79 | 76.77 | 79.46 | 84.39 | 71.90 | 70.00 | 81.20 | **94.52** | 78.78 |
| Competing speech @ +0 dB TBR | 65.98 | 74.25 | 81.55 | 80.19 | 68.96 | 68.00 | 74.24 | 60.93 | 59.54 | 71.60 | **85.94** | 70.16 |
| Competing speech @ -5 dB TBR | 48.17 | 62.63 | **73.80** | 68.93 | 60.43 | 58.48 | 63.17 | 52.64 | 50.98 | 62.07 | 73.07 | 60.55 |
| Instrumental accompaniment @ +20 dB TBR | 99.42 | **99.43** | 96.62 | 98.79 | 88.46 | 95.38 | 93.46 | 93.02 | 80.52 | 88.45 | 99.32 | 91.68 |
| Instrumental accompaniment @ +10 dB TBR | 97.75 | **98.38** | 78.78 | 94.73 | 74.29 | 74.63 | 85.76 | 71.03 | 69.88 | 79.45 | 97.93 | 81.10 |
| Instrumental accompaniment @ +5 dB TBR | 94.45 | **96.12** | 62.33 | 87.06 | 64.85 | 54.70 | 74.98 | 52.02 | 59.53 | 70.22 | 93.97 | 68.58 |
| Instrumental accompaniment @ +0 dB TBR | 84.58 | **90.19** | 44.38 | 71.39 | 53.93 | 33.81 | 55.19 | 32.61 | 43.91 | 55.33 | 76.43 | 51.17 |
| Instrumental accompaniment @ -5 dB TBR | 61.00 | **78.79** | 28.65 | 47.15 | 41.60 | 18.20 | 29.65 | 18.07 | 26.48 | 37.49 | 34.12 | 32.43 |

## Appendix C. Full per-condition voiced retention (%)

| Condition | AstraF0 | RMVPE (CUDA GPU) | SwiftF0 | FCPE (CUDA GPU) | Nebula (Rust AVX) | Praat | SHS | RAPT | Harvest | SWIPE | TorchCREPE (CUDA GPU) | DIO |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rate -4 st | **98.7** | 96.1 | 97.5 | 96.5 | 96.4 | 96.6 | 94.1 | 97.4 | 94.1 | 91.1 | 81.5 | 93.8 |
| rate -2 st | **98.7** | 97.4 | 97.8 | 96.8 | 97.0 | 96.9 | 93.8 | 97.8 | 94.8 | 92.2 | 87.3 | 95.0 |
| rate -1 st | **98.6** | 97.4 | 98.0 | 97.0 | 97.3 | 97.8 | 94.7 | 97.7 | 94.8 | 92.0 | 90.6 | 94.8 |
| rate +1 st | **98.7** | 97.6 | 97.8 | 97.0 | 97.4 | 98.2 | 95.0 | 97.5 | 94.6 | 92.0 | 89.7 | 92.4 |
| rate +2 st | **98.7** | 97.6 | 98.0 | 97.4 | 96.7 | 97.9 | 92.4 | 97.3 | 94.9 | 92.9 | 78.1 | 90.4 |
| rate +4 st | **98.4** | 96.9 | 97.6 | 96.7 | 95.4 | 97.8 | 93.5 | 96.6 | 94.9 | 92.7 | 69.4 | 86.7 |
| reversal | 98.3 | 96.2 | **99.3** | 96.7 | 98.8 | 99.2 | 98.7 | 95.0 | 96.2 | 94.5 | 78.9 | 97.0 |
| reverse + -2 st | **98.1** | 95.3 | 97.6 | 95.6 | 96.7 | 96.9 | 93.7 | 95.5 | 94.6 | 91.7 | 78.4 | 94.7 |
| reverse + +2 st | **97.8** | 95.6 | 97.8 | 96.0 | 96.3 | 97.6 | 92.0 | 94.9 | 94.9 | 90.1 | 73.3 | 90.2 |
| White noise @ +20 dB TBR | **99.3** | 98.8 | 98.7 | 96.8 | 93.3 | 97.3 | 91.3 | 95.7 | 91.6 | 88.0 | 94.5 | 91.9 |
| White noise @ +10 dB TBR | **98.8** | 98.0 | 98.2 | 94.9 | 89.5 | 83.5 | 80.6 | 81.7 | 88.1 | 76.5 | 79.8 | 82.9 |
| White noise @ +5 dB TBR | **98.3** | 96.9 | 97.5 | 94.0 | 85.0 | 63.9 | 66.5 | 63.6 | 81.6 | 61.7 | 62.6 | 69.6 |
| White noise @ +0 dB TBR | **97.8** | 95.2 | 95.8 | 91.4 | 76.5 | 32.2 | 41.4 | 29.5 | 68.6 | 41.1 | 38.0 | 45.9 |
| White noise @ -5 dB TBR | **96.6** | 90.7 | 89.6 | 82.9 | 59.1 | 5.3 | 11.7 | 2.6 | 46.4 | 14.4 | 9.0 | 18.4 |
| Pink noise @ +20 dB TBR | **99.1** | 98.4 | 98.1 | 96.5 | 90.9 | 98.4 | 92.6 | 97.2 | 91.5 | 87.8 | 92.5 | 85.1 |
| Pink noise @ +10 dB TBR | **98.3** | 96.8 | 96.7 | 95.0 | 83.3 | 89.5 | 85.5 | 87.9 | 86.8 | 72.2 | 72.9 | 55.9 |
| Pink noise @ +5 dB TBR | **97.7** | 94.8 | 95.0 | 92.4 | 73.6 | 76.3 | 76.6 | 75.2 | 77.6 | 53.8 | 52.3 | 31.1 |
| Pink noise @ +0 dB TBR | **96.3** | 90.3 | 89.8 | 86.4 | 58.0 | 53.7 | 60.2 | 50.7 | 57.7 | 26.7 | 24.4 | 10.2 |
| Pink noise @ -5 dB TBR | **93.2** | 81.1 | 76.9 | 70.7 | 38.5 | 20.7 | 33.9 | 14.7 | 29.5 | 7.0 | 6.5 | 1.7 |
| Competing speech @ +20 dB TBR | **99.2** | 96.6 | 98.7 | 96.4 | 94.4 | 98.5 | 96.3 | 98.9 | 96.8 | 91.3 | 94.2 | 92.9 |
| Competing speech @ +10 dB TBR | **97.8** | 91.3 | 97.7 | 89.3 | 90.8 | 93.6 | 92.3 | 97.8 | 95.0 | 86.3 | 86.4 | 82.7 |
| Competing speech @ +5 dB TBR | 95.0 | 86.8 | **97.0** | 83.8 | 88.3 | 89.2 | 89.3 | 96.6 | 93.2 | 85.2 | 75.9 | 75.5 |
| Competing speech @ +0 dB TBR | 88.0 | 82.9 | **95.6** | 79.0 | 86.2 | 83.7 | 85.2 | 93.5 | 92.3 | 80.6 | 57.2 | 70.3 |
| Competing speech @ -5 dB TBR | 77.5 | 78.8 | **92.8** | 76.0 | 83.9 | 78.2 | 82.0 | 89.3 | 91.2 | 76.1 | 50.9 | 66.7 |
| Instrumental accompaniment @ +20 dB TBR | **99.0** | 96.4 | 98.0 | 93.9 | 94.7 | 98.3 | 96.5 | 98.7 | 96.2 | 96.1 | 93.2 | 93.3 |
| Instrumental accompaniment @ +10 dB TBR | 98.1 | 92.2 | 97.5 | 84.6 | 93.0 | 94.1 | 92.7 | **98.5** | 93.6 | 91.8 | 84.2 | 83.2 |
| Instrumental accompaniment @ +5 dB TBR | 97.6 | 88.0 | 97.2 | 77.7 | 91.5 | 91.1 | 88.3 | **98.6** | 88.9 | 89.6 | 71.5 | 72.2 |
| Instrumental accompaniment @ +0 dB TBR | 97.2 | 81.6 | 97.7 | 69.9 | 89.4 | 89.5 | 82.1 | **98.5** | 82.5 | 81.2 | 56.5 | 60.7 |
| Instrumental accompaniment @ -5 dB TBR | 96.5 | 73.2 | 98.2 | 64.3 | 87.4 | 89.6 | 79.1 | **98.7** | 79.7 | 74.7 | 47.4 | 51.3 |

