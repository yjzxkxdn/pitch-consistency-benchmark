# Changelog

## [1.3.0] — 2026-12-27

### Added
- **TorchCREPE (CUDA GPU)**: the official pitch-benchmark v2.1 TorchCREPE
  adapter with the full-capacity CREPE model bundled in `torchcrepe` 0.0.24,
  16 kHz input, 16 ms hop, batch size 256, Viterbi decoding, 32.7–1200 Hz
  limits and default aligned-periodicity threshold 0.525. The prediction
  semantics are preserved; only inference execution is moved from CPU to CUDA
  float32. This is the PyTorch TorchCREPE implementation of CREPE, not the
  TensorFlow `crepe` package.
- **DIO**: unmodified official pitch-benchmark v2.1 WORLD DIO + StoneMask
  wrapper on CPU at its default threshold 0.475, with 16 ms frame period and
  the shared 32.7–1200 Hz range; previously an optional unevaluated adapter.
- **Harvest**: unmodified official pitch-benchmark v2.1 WORLD Harvest wrapper
  on CPU at its default settings, 16 ms frame period and 32.7–1200 Hz;
  binary voicing is aligned nearest-neighbour, pitch log-linearly between
  voiced neighbours; previously optional and unevaluated.
- Complete 30-cell results (clean control + 29 probes) × 251 clips for each of
  the three trackers, zero clip errors, included in paired-bootstrap scoring,
  dominance tables, report, figures and release archive.
- Optional install extra `.[crepe]` (`torchcrepe>=0.0.24`); TorchCREPE's
  bundled `full.pth` (88,991,291 B) is SHA-256 verified before loading. DIO
  and Harvest use the already documented `pyworld` dependency.

### Unchanged
- Frozen PCB v1.0 protocol, source manifest digest, transforms, metrics,
  bootstrap seed and all nine v1.2.0 tracker result cells. No threshold was
  tuned against PCB. Audio and third-party weights remain outside the archive.

## [1.2.0] — 2026-12-27

### Added
- **RMVPE (CUDA GPU)** as the ninth evaluated tracker: the official
  pitch-benchmark v2.1 E2E0 DeepU-Net + BiGRU architecture, verified official
  `rmvpe.pt` checkpoint, original 10 ms model clock, 32.7–1200 Hz band mask,
  local weighted-average cents decoder, alignment/chunking rules and default
  aligned-periodicity threshold 0.425 (`>=`) are retained. Only the model and
  mel front-end execution moves to CUDA float32.
- Complete RMVPE results: 30 cells (clean control + 29 probes) × 251 clips,
  zero clip errors; added to paired-bootstrap scoring, dominance tables,
  report and figures.
- `PCB_RMVPE_WEIGHTS` (or `third_party/rmvpe/rmvpe.pt`) locates the external
  checkpoint; its SHA-256 is verified before loading. The 181,184,272-byte
  checkpoint is not redistributed in the repository or release archive.

### Fixed
- Restored UTF-8 text and mathematical/typographic symbols in
  `METHODOLOGY.md` (the v1.1.0 archive had been saved from a GBK/CP936
  misdecode); repaired its Section 5 heading and escaped the pipes in the
  pairwise-testing table row.
- Removed accidentally duplicated README sentences/commands and the stale
  run-log mention; regenerated from `pcb/readme.py`.
- Corrected documentation references to the machine-readable design: it is
  embedded under `design` in `data/source_manifest.json`, not a separate file.
- Refreshed `SHA256SUMS.txt` and the release archive.

### Unchanged
- Protocol, source manifest digest, transformations, metrics, bootstrap seed
  and the eight previously evaluated tracker result cells are unchanged.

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
