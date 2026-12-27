# Pitch Consistency Benchmark (PCB) v1.0 — Methodology and Protocol

This document is the citable, implementation-independent protocol.  Code
in `pcb/` is the reference implementation; `reports/REPORT.md` contains the
measured results and `results/` the raw per-clip statistics.

## 1. Scope and claims

PCB is an **annotation-free metamorphic consistency benchmark** for monophonic
F0 trackers.  It reuses only the clean test audio of lars76/pitch-benchmark
v2.1.  No reference pitch or voicing labels are read by the probe runner or by
the scorer.  Every expected trajectory is derived analytically from the
tracker's own clean output under a known physical transformation of the input.

It answers two questions:

1. **Equivariance:** when the input is transformed by direct playback-rate
   resampling or time reversal, does the tracker's output transform as physics
   requires?
2. **Interference stability:** when noise, competing speech or instrumental
   accompaniment is added, how much does the tracker drift from its own clean
   trajectory?

It does **not** measure absolute pitch accuracy, does not rank musical quality,
and cannot detect every stably wrong extractor.  It is designed as a cheap,
deterministic complement to labeled accuracy benchmarks such as
pitch-benchmark v2.1.

## 2. Frozen design

| Item | Value |
|---|---|
| Version | PCB v1.0.0 |
| Source audio | clean `test/audio/identity` of pitch-benchmark v2.1, 10 corpora, 251 clips, 1638.31 s, 16 kHz mono, CC BY-NC-SA 4.0 |
| Source manifest digest | `9291909b5586f2f580835009aa671e9ecec2f5eee93efc613cd042cad945e361` |
| Analysis grid | canonical 16 ms frames (`hop=256` at 16 kHz), same as official benchmark |
| Edge guard | frames within 100 ms of either clip boundary excluded |
| Shared pitch domain | 32.7–1200 Hz = union of the official corpus search ranges |
| Rate shifts | −4, −2, −1, +1, +2, +4 semitones (rational approximation denominator ≤ 500; actual factor stored per cell) |
| Reversal | exact sample reversal, plus reverse×rate at −2 and +2 semitones |
| Tolerances | primary 50 cents; also report <10/<25/<100/<200 cents |
| Interference | white noise, pink 1/f noise, competing real speech, two-line instrumental accompaniment |
| TBR levels | +20, +10, +5, 0, −5 dB target-to-background RMS ratio over the whole clip |
| Scored cells per tracker | 29 probes = 9 geometric + 20 interference (clean identity control is QC, not scored) |
| Co-headline score | PCB = 0.5 × GEI + 0.5 × ISI |
| Uncertainty | paired clip-cluster bootstrap, 20,000 draws, common random numbers across trackers/conditions |
| Pairwise testing | single-step max-\|t\| studentized bootstrap, FWER α = 0.05 |
| Trackers evaluated | AstraF0, Nebula (Rust AVX), FCPE (CUDA GPU), RMVPE (CUDA GPU), TorchCREPE (CUDA GPU), SwiftF0, Praat, DIO, RAPT, SWIPE, SHS, Harvest (12) |

The full machine-readable design is embedded under `design` in
`data/source_manifest.json`, alongside the source manifest.  `environment.json`
records library versions and SHA-256 hashes of the evaluated external
weight/binary artefacts.

## 3. Source audio and splits

All 251 clean test clips rendered by the official benchmark are used:
APLAWD (16), AVID (26), Bach10Synth (23), FDA (40), KEELE (20), OSFGlottis
(25), SVD (26), SpeechSynth (26), URMP (25), Vocadito (24).  Mean clip length
is 6.53 s (range 0.58–10.0 s); total 27.3 min.  Calibration/valid clips are not
needed and are not included.  The dataset itself is not redistributed; PCB
stores relative paths, durations and per-file SHA-256.

Corpora are equally weighted in every aggregate, regardless of clip count or
duration, as in the official benchmark.  Trackers process float audio in the
same paired order for every condition.

## 4. Trackers and operating points

All trackers run at fixed default operating points published before scoring.
FCPE, RMVPE and TorchCREPE run on CUDA GPU in float32; all other evaluated
trackers run on CPU. No confidence threshold, pitch range or hyperparameter is
tuned against PCB. Neural trackers are independent models; they are not
trained on the PCB protocol. The evaluated set covers neural (AstraF0, FCPE,
RMVPE, TorchCREPE, SwiftF0), probabilistic DSP (Nebula GMM/IF-SNR/Viterbi with
Rust AVX), WORLD analysis-by-synthesis estimators (DIO, Harvest), and
classical time-domain / frequency-domain / autocorrelation estimators (RAPT,
SWIPE, Praat, SHS).

| Tracker | Version / artefact | Fixed operating point |
|---|---|---|
| AstraF0 | local upstream commit `f1b4d62`, `astraf0.pt` SHA-256 `439ea8…bf3c1` | provider README defaults: confidence threshold 0.06 (`>`), period refinement weight 0; raw model run at threshold 0 for linear confidence alignment then 0.06 gate; one Torch thread |
| Nebula | user-provided Rust AVX `nebula.dll`, SHA-256 `42c372…77490`, GPL-3.0-or-later | native binary voiced/unvoiced output (`Hz>0`) at recommended 5 ms hop; no confidence; DLL internal threads unchanged |
| FCPE (CUDA GPU) | `torchfcpe` 0.0.4 bundled `fcpe_c_v001.pt` (43,363,260 B, SHA-256 in `environment.json`) | official pitch-benchmark v2.1 FCPE adapter semantics: `local_argmax` decoder, band mask 32.7–1200 Hz, linear confidence alignment, default threshold 0.50; model and mel front-end on CUDA GPU in float32, one worker. Verified against the official CPU adapter on one reference clip (identical voiced mask; ≤0.12 cent maximum numeric difference). |
| RMVPE (CUDA GPU) | official pitch-benchmark v2.1 `E2E0` architecture; `rmvpe.pt` 181,184,272 B, SHA-256 `6d62215f…c4ec193` in `environment.json` | official adapter semantics: 10 ms native clock, band mask 32.7–1200 Hz, local weighted-average cents decoder, linear pitch/periodicity alignment, default aligned-periodicity threshold 0.425 (`>=`); model and mel front end on CUDA GPU in float32. |
| TorchCREPE (CUDA GPU) | `torchcrepe` 0.0.24 bundled full-capacity CREPE `full.pth` (88,991,291 B, SHA-256 in `environment.json`) | official pitch-benchmark v2.1 TorchCREPE adapter semantics: full model, 16 kHz, hop 256, batch size 256, Viterbi decoding, 32.7–1200 Hz limits, default aligned-periodicity threshold 0.525 (`>=`), linear alignment; prediction on CUDA GPU in float32 (PyTorch port of CREPE, not the TensorFlow `crepe` package). On one reference clip GPU and CPU agreed on all 269 voiced frames but differed by a median 7.90 cents (max 32.50 cents) due to backend floating-point rounding in pitch-bin decoding; see `environment.json`. |
| SwiftF0 | `swift-f0` 0.3.0 bundled `model.onnx` (135,090 B), ONNX Runtime 1.32.0 | official pitch-benchmark v2.1 wrapper; native 16 kHz, frame period 16 ms, `threads=1`, linear confidence alignment, default threshold 0.50; CPU. |
| Praat | official v2.1 wrapper, Parselmouth | official default threshold 0.60; autocorrelation method defaults |
| DIO | official v2.1 wrapper, PyWORLD 0.3.5, CPU | DIO + StoneMask at the official default threshold 0.475, 16 ms frame period, 32.7–1200 Hz; binary voicing, official alignment |
| Harvest | official v2.1 wrapper, PyWORLD 0.3.5, CPU | WORLD Harvest defaults at 16 ms frame period, 32.7–1200 Hz; binary voicing aligned nearest-neighbour, pitch log-linearly between voiced neighbours |
| RAPT | official v2.1 wrapper, PySPTK | official default threshold 0.325; voice-bias mapped to −0.6–0.7 |
| SWIPE | official v2.1 wrapper, PySPTK | official default threshold 0.45; threshold mapped to 0.2–0.5 |
| SHS | official v2.1 wrapper, Parselmouth | official base default threshold 0.50 on aligned strength |

Classical wrappers are imported unchanged from the official snapshot and
configured at 16 kHz with `hop_size=256` and the shared domain 32.7–1200 Hz.
They supply native outputs aligned by the official linear/nearest rules.

Neural alignment uses the official `resampling.resample_to_grid` rule: pitch
linear in log-frequency between voiced neighbours, otherwise nearest voiced
frame; confidence linear for continuous-confidence outputs; Nebula's
binary voiced flag resampled nearest-neighbour.  All outputs are placed on the
same implicit grid `t_j = j × 0.016 s` and clipped to [32.7, 1200] Hz.

The published tracker set contains only publicly available tools; unpublished internal projects are outside this release and do not appear in any result.

## 5. Transformations

### 5.1 Direct playback-rate resampling (rate/pitch shift with tempo change)

Playback rate $r>0$: $y(t)=x(rt)$.  Thus every frequency and F0 is multiplied
by $r$, duration by $1/r$, and temporal features (speech rate, vibrato rate,
formants, spectral envelope) are scaled together.  This is intentionally the
simplest "tape speed / chipmunk" transformation: no WSOLA, PSOLA, phase
vocoder, or time-stretch stage is involved, so there is no
algorithm-dependent F0 distortion beyond band-limited resampling.

Implementation: `r = Fraction(2^(s/12)).limit_denominator(500) = p/q` in
lowest terms; `scipy.signal.resample_poly(x_float64, up=q, down=p)` gives a
polyphase FIR band-limited output at spacing `1/(r·fs)`, relabelled to fs.
This yields $x(r t)$ sampled at fs: duration $T/r$, pitch $\times r$.
Actual rational factor and cents offset are recorded per cell.  Float32 audio
is used for inference; one global peak-guard gain (`0.999/max`) is applied only
if the output would exceed full scale.  This couples pitch, tempo, formants
and vibrato: it is a valid analytic consistency probe and an OOD stress axis,
not a natural pitch-change corpus.

### 5.2 Reversal

Exact integer reversal $Jx[n]=x[N-1-n]$, no resampling.  Time origin maps as
$T_{\rm rev}=(N-1)/f_s$; expected $f_{Jx}(t)=f_x(T_{\rm rev}-t)$ and voicing
is mirrored.  Reversal of an entire clip is non-physiological (reversed
attacks/offsets/phonation), so it diagnoses temporal equivariance and
causal/streaming asymmetry rather than natural recording performance.

### 5.3 Reversal×rate

Exact reversal followed by direct resampling at s ∈ {−2,+2} semitones:
$y(t)=Jx(rt)$.  Expected at transformed time $t/r$ is
$r f_x(T_{\rm rev}-t)$, voicing mirrored.  No WSOLA is used.

### 5.4 Additive interference

The probe is $y=x+\alpha b$ where $x$ is the clean target, $b$ a unit-RMS
interference bed aligned to the clip, and
$$20\log_{10}\frac{\mathrm{rms}(x)}{\mathrm{rms}(\alpha b)}=\mathrm{TBR}\ \text{(dB)}$$
over the whole clip (not active-frame RMS).  The target F0 is unchanged by
linear addition, so the expected trajectory is the tracker's own clean output
at the same frame times.  Because the reference is a behavioural clean
baseline, this axis is termed **interference stability** rather than exact
label equivariance.  One global peak-guard gain is applied to the mixture only
if it exceeds 0.999; this preserves TBR exactly.

Interference beds:

- **white**: NumPy PCG64 standard normal, mean-centred, unit RMS.
- **pink**: white Gaussian spectrum multiplied by $1/\sqrt f$ (PSD ∝ 1/f), DC
  zeroed, inverse real FFT, mean-centred, unit RMS.
- **speech**: one real clean speech recording from the official speech corpora
  {AVID, APLAWD, FDA, KEELE, OSFGlottis, SVD}, excluding clips from the target's
  own corpus; deterministic SHA-256-derived RNG selects donor and contiguous
  crop.  If no donor is long enough a 20 ms raised-cosine cyclic join is used.
- **music**: one Bach10Synth and one URMP clean recording (excluding target clip
  if it belongs to that corpus), selected and cropped by the same deterministic
  rule; each unit-RMS normalised, RMS-equal summed, then bed normalised to unit
  RMS.  This forms a two-line instrumental accompaniment.

For every target clip and type, the same seed/donor/crop is reused at all five
TBR levels, giving a paired dose–response curve.  Noise/donor choices are
independent of the tracker and of the level.

## 6. Frame alignment and residual definitions

Let `E(x)` be clean canonical output (pitch and voicing).  For each clean frame
time $t_j$ inside the 100 ms guard:

- Forward rate probe: query the probe output $E(R_r x)$ at $t_j/r$; expected
  reference is $r\,E(x)(t_j)$.
- Reversed probe: query probe output at $t_j$; expected reference is
  $E(Jx)(T_{\rm rev}-t_j)$ (the clean trajectory reversed), same frequency.
- Reversed×rate: query probe output at $t_j/r$; expected is
  $r\,E(x)(T_{\rm rev}-t_j)$.
- Interference: query probe output at $t_j$; expected is $E(x)(t_j)$.
- Clean control: identity $E(x)$ vs itself; used only for QC, always 100% on
  voiced frames.

Trajectory queries use the official sampling rule (log-frequency linear
between voiced frames; nearest voiced frame if either neighbour is unvoiced;
unvoiced if nearest is unvoiced).  Pitch tracks are zeroed where unvoiced.

Expected pitch is required to lie inside the common domain [32.7,1200] Hz;
otherwise the frame is excluded from the denominator and counted in
`n_range_excluded`.  This avoids penalising a tracker for a probe that leaves
its declared range, and guarantees a common frame set across methods.

Residual:
$$\delta_j = 1200\log_2\!\left(\frac{f_{\text{probe}}(t')}{r\,
f_{\text{clean-trajectory}}(t)}\right)\ \text{cents}.$$
For interference $r=1$.

**Primary endpoint — End-to-end consistency @50 cents (E2E@50):**
$$ \mathrm{E2E@50}=100\cdot
\frac{\#\{j:\ \text{baseline voiced in domain},\ \text{probe voiced},\ |\delta_j|<50\}}
{\#\{j:\ \text{baseline voiced in domain}\}}. $$
Dropped probe voicing counts as a failure.  A tracker that outputs nothing
has an empty denominator and is flagged degenerate/undefined rather than
credited with consistency.

Secondary metrics:

- **Conditional agreement @50c**: within 50 cents among frames voiced in both
  runs = `n_within_50 / n_both`.
- **Voiced retention**: `n_both / n_ref`; dropout is `1 − retention`.
- **Unvoiced retention** / **false activation** on probe-unvoiced reference
  frames.
- **Voicing agreement**: (both voiced + both unvoiced) / scored frames.
- **Residual distribution** on jointly voiced frames: median, p90, p95 and mean
  absolute cents (clip-macro) and mean signed cents (positive = probe sharper
  or higher than expected).
- **Octave inconsistency**: fraction of jointly voiced frames with
  $\delta\in[1100,1300]$ (up) or $\delta\in[-1300,-1100]$ (down) cents, i.e.
  about an octave above/below the transported baseline.
- Thresholds also recorded at <10, <25 and <200 cents (strict inequalities).

## 7. Aggregation, headline indices and statistics

For each tracker and probe, counts are pooled within each corpus; each of the
10 corpora is then weighted equally.  Source clips therefore contribute
proportionally to frame counts inside a corpus, while every corpus counts
equally in macro averages.  Because analysis is on original clean frame times,
rate-shift probes do not gain weight when resampling makes audio longer.

- **GEI — Geometric Equivariance Index**: unweighted mean of E2E@50 over the
  9 geometric probes (6 rate shifts, reversal, 2 reversal×rate probes).
- **ISI — Interference Stability Index**: unweighted mean of E2E@50 over the
  20 interference cells (4 types × 5 TBR levels).
- **PCB Score**: `0.5 × GEI + 0.5 × ISI`, percentages, higher is better.
  This fixed 50/50 co-headline balances exact physical equivariance and
  stability under corruption; no result-dependent weighting is used.
- Subindices (mean E2E@50): rate (six pure rate shifts), reversal, reverse×rate,
  noise (10 white/pink cells), speech (5), music (5).  Reported alongside the
  headline; curves should always be inspected in addition to aggregate means.

### Uncertainty

- **Paired clip-cluster bootstrap**: within each corpus, resample its source
  clip indices with replacement (same draw count as original clips); compute
  corpus-pooled E2E@50 per tracker and probe, macro across corpora, then
  across probes.  All trackers and all 29 conditions share the same resampled
  clip indices in a replicate (common random numbers), preserving pairing.
  20,000 replicates; 95% CI is 2.5–97.5 percentile.  Thresholds/operating points
  are fixed and not reselected; intervals condition on the fixed ten corpora.
  RNG seeds: `SeedSequence([20261226, 7301, crc32(corpus)])`, PCG64.
- **Pairwise dominance**: for every pair (a,b), studentised differences use
  bootstrap SE; critical value is 95th percentile of the maximum absolute
  studentised difference over all pairs at once (single-step max-|t|, family
  wise α=0.05).  `diff_hat ± crit·SE` excluding zero is a significant win;
  otherwise undetermined.  Results saved for PCB, GEI, ISI and every subindex.

## 8. Quality control

- Clean identity cell for every tracker must be 100% E2E@50 on its voiced
  frames; it is stored as a sanity control and excluded from scoring.
- All trackers must have 30 complete cells (clean + 29 probes) over all 251
  clips with `status=ok`, `error_count=0`; incomplete/error cells are not
  scored and must be rerun.  Result cells are written atomically and resumed
  from cache.  Trackers were run in isolated per-tracker process pools with bounded
  concurrency (FCPE 1 GPU worker; SwiftF0 2; Nebula 6; SWIPE 2; Astra 3;
  Praat/RAPT/SHS 2) to keep memory use predictable. Any interrupted or failed
  cells were discarded and rerun from valid cached cells; final results have
  zero clip errors.
- Unit tests cover analytic frequency/duration scaling, exact reversal, noise
  determinism and RMS, TBR calibration, residual/quantile/dropout algebra,
  analytic equivariance identities, scoring/CI reproducibility and report
  generation.  See `tests/` and `results/` raw cells.

## 9. Threats to validity and release checklist

1. Self-consistency can reward stable error; always accompany with clean
   activity coverage and an annotated accuracy benchmark.  PCB makes no
   accuracy claim.
2. Interference stability compares to the tracker's own baseline, not
   ground-truth target F0; at low TBR the target may be inaudible and a tracker
   may legitimately switch to a dominant interferer's pitch.  Report curves by
   type/level; ISI is a fixed descriptive macro, not a claim of ideal
   perception.
3. Direct resampling is deliberately simple and analytically exact for F0
   scaling but non-natural (tempo/formant/vibrato coupled).  Reversal is also
   non-natural.  Neither replaces natural domain evaluation.
4. Fixed defaults/ranges; alternate thresholds or GPU/streaming variants are
   out of scope. FCPE, RMVPE and TorchCREPE are evaluated on GPU, not CPU, so
   their runtime advantage over CPU-only algorithms is hardware-dependent; DIO
   and Harvest are evaluated with the official CPU pyworld wrappers. pYIN
   remains an optional unevaluated adapter. TorchCREPE GPU results use the same
   model and decoder options as the official CPU wrapper but are not bitwise
   identical to CPU execution (see tracker table and `environment.json`).
5. Unpublished trackers are excluded; no private artefacts, weights, or
   private baseline hashes are redistributed.
6. Dataset audio and third-party models keep their own licenses; see
   `THIRD_PARTY.md`.  Dataset is research-only CC BY-NC-SA 4.0.

