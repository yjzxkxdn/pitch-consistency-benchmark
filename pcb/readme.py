"""Render the top-level README from the frozen summary (keeps numbers in sync)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .adapters import TRACKER_METADATA
from .manifest import default_project_root
from .report import display


def _ci(idx: dict, digits: int = 2) -> str:
    v = idx["value_pct"]
    c = idx.get("ci95_pct")
    if c:
        return f"{v:.{digits}f} [{c[0]:.{digits}f}, {c[1]:.{digits}f}]"
    return f"{v:.{digits}f}"


def render_readme(summary: dict) -> str:
    order = summary["order"]
    idx = summary["suite_indices"]
    cond = summary["conditions_by_tracker"]
    clean = summary["clean_control"]
    man = json.loads((default_project_root() / "data" / "source_manifest.json").read_text(encoding="utf-8"))
    L: list[str] = []
    A = L.append
    A("# Pitch Consistency Benchmark (PCB)")
    A("")
    A(f"**Version {__version__}** · annotation-free · metamorphic / equivariance & robustness evaluation for monophonic F0 trackers")
    A("")
    A("PCB asks a different question from accuracy benchmarks: **does a tracker's own clean F0 output change according "
      "to physics when the audio is transformed in a way with a known F0 action, and does it stay stable under noise "
      "and accompaniment?** No reference pitch labels are used for scoring. It reuses the clean test split of "
      "[lars76/pitch-benchmark v2.1](https://github.com/lars76/pitch-benchmark): **10 corpora, 251 clips, 27.3 minutes, "
      "16 kHz mono**.")
    A("")
    A("**Full report:** [`reports/REPORT.md`](reports/REPORT.md) · **web version:** [`reports/report.html`](reports/report.html) · "
      "**protocol:** [`METHODOLOGY.md`](METHODOLOGY.md) · **raw summary:** [`results/summary.json`](results/summary.json)")
    A("")
    A("## Results at a glance")
    A("")
    A("| Tracker | **PCB Score ↑ [95% CI]** | GEI ↑ [95% CI] | ISI ↑ [95% CI] | Rate avg ↑ | Reversal ↑ | Noise avg ↑ | Competing speech ↑ | Music accomp. ↑ | Clean voiced coverage |")
    A("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for i, t in enumerate(order):
        A(f"| **{display(t)}** | **{_ci(idx[t]['pcb'])}** | {_ci(idx[t]['gei'])} | {_ci(idx[t]['isi'])} | "
          f"{idx[t]['rate']['value_pct']:.1f} | {idx[t]['reverse']['value_pct']:.1f} | "
          f"{idx[t]['noise']['value_pct']:.1f} | {idx[t]['speech']['value_pct']:.1f} | "
          f"{idx[t]['music']['value_pct']:.1f} | {clean[t]['clean_voiced_coverage_pct']:.1f}% |")
    A("")
    A("*All numbers are percentages of clean-baseline voiced frames that remain consistently tracked (higher is better). "
      "Brackets are paired clip-cluster bootstrap 95% confidence intervals (20,000 draws). "
      "**PCB Score = 0.5·GEI + 0.5·ISI.** GEI: mean end-to-end consistency @50 cents (E2E@50) over nine geometric probes; "
      "ISI: mean E2E@50 over 20 additive-interference cells (4 types × 5 TBR levels). "
      "Clean voiced coverage is an activity diagnostic only and is not part of the score.*")
    A("")
    A("### What is measured")
    A("")
    A("| Probe family | Conditions | Expected relation on the clean output $f_x(t)$ |")
    A("|---|---|---|")
    A("| **Direct playback-rate resampling** (pitch + tempo together, no WSOLA/phase vocoder) | −4, −2, −1, +1, +2, +4 semitones | $f_{R_r x}(t/r)=r\\,f_x(t)$; duration ×$1/r$, F0 ×$r$ |")
    A("| **Time reversal** | full-clip exact reversal | $f_{Jx}(t)=f_x(T_{\\mathrm{rev}}-t)$; voicing mirrored |")
    A("| **Reversal × rate** | −2, +2 semitones on reversed audio | both relations composed |")
    A("| **White / pink noise** | +20, +10, +5, 0, −5 dB TBR | target F0 unchanged; stability vs own clean output |")
    A("| **Competing speech** | same TBR levels | real speech donor from a different official speech corpus |")
    A("| **Instrumental accompaniment** | same TBR levels | RMS-equal two-instrument bed from Bach10Synth + URMP |")
    A("")
    A("**Primary endpoint E2E@50:** fraction of clean-baseline voiced frames (inside the shared 32.7–1200 Hz domain) "
      "for which the probe output is also voiced and lies within 50 cents of the analytically transported baseline. "
      "A voiced dropout counts as failure. The headline therefore penalises pitch drift, octave changes and voicing "
      "dropouts together. The full report also lists conditional pitch agreement among jointly voiced frames, voiced "
      "and unvoiced retention, residual quantiles, octave-inconsistency rates and every per-condition table.")
    A("")
    A("### Key findings")
    A("")
    dom = summary.get("dominance", {})
    A(f"- **Overall consistency ranking (PCB Score):** " +
      " > ".join(f"{display(t)} ({idx[t]['pcb']['value_pct']:.2f}%)" for t in order) + ".")
    if dom and "pcb" in dom:
        sig = [v for v in dom["pcb"]["pairs"].values() if v["significant"]]
        A(f"- **Paired bootstrap significance:** {len(sig)} of {dom['pcb']['n_pairs']} pairwise PCB comparisons are "
          "significant after max-|t| multiple-comparison correction; full simultaneous intervals are in the report "
          "and `results/tables/pairwise.csv`.")
    for suite, label in [("gei", "Geometric equivariance"), ("reverse", "Time-reversal equivariance"),
                         ("noise", "Noise stability"), ("speech", "Competing-speech stability"),
                         ("music", "Instrumental-accompaniment stability"), ("isi", "Interference stability")]:
        best = max(order, key=lambda t: idx[t][suite]["value_pct"])
        worst = min(order, key=lambda t: idx[t][suite]["value_pct"])
        A(f"- **{label}:** highest {display(best)} ({idx[best][suite]['value_pct']:.1f}% E2E@50); "
          f"lowest {display(worst)} ({idx[worst][suite]['value_pct']:.1f}%).")
    # most/least stable under interference summary
    A("")
    A("> **Interpretation.** Consistency is not accuracy. A stably wrong tracker (for example constant-pitch or "
      "all-unvoiced) can appear consistent; clean voiced coverage and degenerate-output guards are therefore reported. "
      "Interference probes use each tracker's own clean output as the reference; low TBR makes the target non-dominant "
      "or inaudible, so inspect the per-type/per-level curves rather than only ISI. Direct resampling couples pitch, "
      "tempo, formants and vibrato (tape/chipmunk effect), and reversal is non-natural; both are deliberate analytic "
      "stress probes. PCB complements—not replaces—an annotated accuracy benchmark.")
    A("")
    A("## Dataset and design at a glance")
    A("")
    A("| Corpus | Test clips | Audio (s) | Mean clip (s) |")
    A("|---|---:|---:|---:|")
    for corpus in sorted(man["corpora"]):
        st = man["corpora"][corpus]
        A(f"| {corpus} | {st['clips']} | {st['audio_seconds']:.1f} | {st['audio_seconds'] / st['clips']:.2f} |")
    A("")
    A(f"- **Source:** `test/audio/identity` (clean) of pitch-benchmark v2.1 snapshot `9d6bab2`; manifest digest "
      f"`{summary['manifest_digest']}`. Audio is **not redistributed**; `data/source_manifest.json` stores paths, sizes, "
      "durations and SHA-256 hashes. Original dataset license: CC BY-NC-SA 4.0, research use only.")
    A("- **Scored probes:** 29 per tracker = 9 geometric + 20 interference. Clean identity control (E(x) vs E(x)) is a "
      "pipeline sanity cell and is not scored.")
    A("- **Statistics:** paired clip-cluster bootstrap over source clips within each corpus (20,000 replicates, common "
      "random numbers across trackers/conditions); pairwise single-step max-|t| dominance at family-wise α = 0.05. "
      "CIs apply to the fixed ten corpora and their clips.")
    A("- **Determinism:** all noise seeds, donor choices/crops and rational rate factors are deterministic; data, design, "
      "package versions and artefact SHA-256 are recorded in `data/`, `environment.json`.")
    A("")
    A("## Evaluated trackers")
    A("")
    A("| Tracker | Family | Release / source | Fixed operating point |")
    A("|---|---|---|---|")
    for t in order:
        m = TRACKER_METADATA[t]
        A(f"| {display(t)} | {m.family} | {m.release} | {m.operating_point} |")
    A("")
    A("Classical trackers are unmodified official pitch-benchmark v2.1 wrappers evaluated at 16 kHz, hop 256 samples, "
      "shared search range 32.7–1200 Hz and official default thresholds. Neural outputs use the official alignment "
      "rules; Nebula's binary voicing uses nearest-neighbour resampling. All trackers are clipped to the shared domain. "
      "No threshold is tuned against consistency scores.")
    A("")
    A("## Install")
    A("")
    A("```bash")
    A("python -m pip install -e .")
    A("# optional classical trackers used in the reference run:")
    A("python -m pip install -e '.[classical]'")
    A("# TorchCREPE full model (needs a CUDA-enabled torch install for the reference GPU run):")
    A("python -m pip install -e '.[crepe]'")
    A("```")
    A("")
    A("AstraF0, the externally supplied Nebula Rust AVX DLL and the official RMVPE checkpoint are external artefacts (hashes in `environment.json`). FCPE runs the official adapter's bundled `torchfcpe` model on CUDA GPU in float32; SwiftF0 runs the package's ONNX model on CPU with one thread. RMVPE runs the official pitch-benchmark v2.1 E2E0 architecture and decoding rules on CUDA GPU in float32 with the separately downloaded, SHA-256-verified checkpoint; no weights are redistributed. "
      "Place the RMVPE checkpoint at `third_party/rmvpe/rmvpe.pt` or set `PCB_RMVPE_WEIGHTS` to its path. "
      "TorchCREPE runs the bundled `torchcrepe` 0.0.24 full-capacity weights with the official pitch-benchmark v2.1 prediction semantics (Viterbi decoding, batch 256) on CUDA in float32; this is the PyTorch TorchCREPE port, not the TensorFlow `crepe` package. DIO and Harvest use unmodified official `pyworld` wrappers on CPU. "
      "Set `PCB_ASTRA_SRC`, `PCB_NEBULA_DLL`, `PCB_PITCH_BENCHMARK_SRC`, `PCB_RMVPE_WEIGHTS` and `PCB_TORCHCREPE_DEVICE` if paths/devices differ from the local defaults. Get the original audio from Hugging Face `lars1234/pitch-benchmark` (`eval.tar`, research-only).")
    A("")
    A("## Reproduce")
    A("")
    A("```powershell")
    A("python -m pcb manifest")
    A("# reference run used isolated per-tracker pools to bound memory")
    A("# run trackers in isolated pools (cached baselines/cells are skipped)")
    A("python -m pcb run --trackers fcpe --workers 1      # CUDA GPU (FP32)")
    A("python -m pcb run --trackers swift --workers 2     # ONNX Runtime CPU")
    A("python -m pcb run --trackers rmvpe --workers 2    # CUDA GPU (FP32), official RMVPE checkpoint")
    A("python -m pcb run --trackers torchcrepe --workers 2 # CUDA GPU (FP32), TorchCREPE full")
    A("python -m pcb run --trackers harvest --workers 16  # CPU WORLD Harvest")
    A("python -m pcb run --trackers dio --workers 6      # CPU WORLD DIO + StoneMask")
    A("python -m pcb run --trackers nebula --workers 6")
    A("python -m pcb run --trackers swipe --workers 2")
    A("python -m pcb run --trackers astra --workers 3")
    A("python -m pcb run --trackers praat --workers 2")
    A("python -m pcb run --trackers rapt --workers 2")
    A("python -m pcb run --trackers shs --workers 2")
    A("python -m pcb score --root .")
    A("python -m pcb report --root .")
    A("python -m pytest -q tests")
    A("```")
    A("")
    A("Or `scripts/run_full.ps1` / `scripts/run_full.sh`. Results resume from completed JSON cells. `python -m pcb trackers` "
      "lists adapters and defaults. Tests cover analytic transforms, metrics, scoring/bootstrap reproducibility and "
      "report rendering.")
    A("")
    A("## Repository layout")
    A("")
    A("```")
    A("pcb/                  reference implementation (config, manifest, transforms, adapters, metrics, runner, scoring, report)")
    A("data/                 source_manifest.json (251 clip hashes; embedded frozen protocol design)")
    A("results/              cells/<tracker>/<condition>.json, baselines/*.npz, summary.json, tables/*.csv")
    A("reports/              REPORT.md, report.html, figures/*.png|svg")
    A("tests/                23 automated tests")
    A("scripts/              reproduction launchers")
    A("METHODOLOGY.md        full protocol, definitions, threats to validity")
    A("environment.json      exact system/library versions and artefact checksums")
    A("LICENSE               MIT for PCB code only")
    A("THIRD_PARTY.md        dataset/tracker licenses and attribution")
    A("CITATION.cff          citation metadata")
    A("CHANGELOG.md")
    A("```")
    A("")
    A("### Result tables")
    A("")
    A("- [`results/tables/leaderboard.csv`](results/tables/leaderboard.csv) — headline indices with CIs and clean coverage")
    A("- [`results/tables/by_condition.csv`](results/tables/by_condition.csv) — all 29 probes × trackers, full diagnostics")
    A("- [`results/tables/by_corpus.csv`](results/tables/by_corpus.csv) — per-corpus suites; long form in `by_corpus_condition.csv`")
    A("- [`results/tables/pairwise.csv`](results/tables/pairwise.csv) — paired differences, simultaneous intervals, significance")
    A("")
    A("## Citation and license")
    A("")
    A("PCB code: MIT (`LICENSE`). The source audio retains CC BY-NC-SA 4.0 (research-only) and is not redistributed. "
      "AstraF0, Nebula, RMVPE, TorchCREPE, Praat/Parselmouth, WORLD/pyworld, SPro/PySPTK, librosa and official wrappers retain their own "
      "licenses; see `THIRD_PARTY.md`. If you use the benchmark, cite pitch-benchmark v2.1 and the evaluated trackers; "
      "metadata is in `CITATION.cff`. To propose a new tracker, implement the adapter interface and submit a results "
      "cell set with a fixed default operating point; do not tune on the probe grid.")
    A("")
    return "\n".join(L) + "\n"


def write_readme(root: Path | None = None, results_dir: Path | None = None) -> Path:
    root = Path(root) if root else default_project_root()
    results_dir = Path(results_dir) if results_dir else root / "results"
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    path = root / "README.md"
    path.write_text(render_readme(summary), encoding="utf-8")
    print(f"[readme] wrote {path}")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(default_project_root()))
    ap.add_argument("--results", default=None)
    args = ap.parse_args(argv)
    write_readme(Path(args.root), Path(args.results) if args.results else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
