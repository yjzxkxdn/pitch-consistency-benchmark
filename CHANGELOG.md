# Changelog

## [1.1.0] — 2026-12-27

### Added
- **FCPE (CUDA GPU)** and **SwiftF0** added to the published tracker set with
  complete 30-cell runs under the unchanged PCB v1.0 protocol:
  - FCPE uses the official pitch-benchmark v2.1 FCPE semantics with CUDA
    float32 forward pass / mel frontend on the bundled `torchfcpe` 0.0.4
    model on an NVIDIA RTX 3070 Laptop GPU.
  - SwiftF0 uses the official wrapper with `swift-f0` 0.3.0 ONNX Runtime CPU
    (one ONNX thread).
- Evaluated public tracker set is now eight models: AstraF0, Nebula (Rust AVX),
  FCPE (CUDA GPU), SwiftF0, Praat, SHS, RAPT, SWIPE.
- Protocol, source manifest digest, transform definitions and scoring are
  unchanged from v1.0.0; existing cells are reused and results are extended.

### Unchanged
- Dataset audio is not redistributed.
- Unpublished/private trackers remain excluded. Slower optional adapters DIO,
  pYIN and Harvest remain unevaluated.

## [1.0.0] — 2026-12-26

### Added
- Frozen PCB v1.0 protocol over the clean test split of pitch-benchmark v2.1
  (10 corpora, 251 clips, 1638.31 s, 16 kHz mono).
- Exact geometric equivariance probes: direct band-limited resampling at
  −4/−2/−1/+1/+2/+4 semitones, exact reversal, and reversal×rate at ±2 semitones.
- Additive interference grid: white noise, pink (1/f) noise, competing speech,
  and two-instrument accompaniment, each at +20/+10/+5/0/−5 dB TBR over the clip.
- End-to-end consistency @50 cents (E2E@50) primary endpoint, conditional pitch
  agreement, voicing retention/activation diagnostics, residual quantiles and
  octave-inconsistency rates.
- Balanced co-headline PCB Score = 0.5·GEI + 0.5·ISI with paired clip-cluster
  bootstrap (20,000 draws), simultaneous max-|t| pairwise dominance, CSV tables,
  static HTML/Markdown report and SVG/PNG figures.
- Evaluated public tracker set (6): AstraF0, Nebula (Rust AVX), Praat, RAPT,
  SWIPE, SHS.  Slower optional adapters (DIO, pYIN, Harvest) and unpublished
  trackers are excluded from the release results.
- Deterministic in-memory probe rendering; manifests and artefact hashes;
  23 automated tests covering analytic transforms, metrics and scoring/report.

### Notes
- PCB measures consistency, not accuracy; no pitch/voicing annotations are read.
- Dataset audio is not redistributed.

