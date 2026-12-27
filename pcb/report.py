"""Publication report, figures and HTML for the Pitch Consistency Benchmark."""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from . import __version__, config
from .adapters import TRACKER_METADATA, tracker_info_document
from .manifest import default_project_root


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def fnum(v: Any, digits: int = 1) -> str:
    if v is None:
        return "–"
    try:
        x = float(v)
    except Exception:
        return str(v)
    if not math.isfinite(x):
        return "–"
    return f"{x:.{digits}f}"


def signed(v: Any, digits: int = 2) -> str:
    if v is None:
        return "–"
    return f"{float(v):+.{digits}f}"


def display(tracker_id: str) -> str:
    m = TRACKER_METADATA.get(tracker_id)
    return m.display if m else tracker_id


def md_table(rows: list[list[Any]], header: list[str], aligns: list[str] | None = None) -> str:
    if aligns is None:
        aligns = ["---"] + ["---:"] * (len(header) - 1)
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(aligns) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(x) for x in row) + " |")
    return "\n".join(out)


def winner_mark(values: list[float | None], higher: bool = True) -> list[bool]:
    finite = [v for v in values if v is not None and isinstance(v, (int, float))
              and math.isfinite(float(v))]
    if not finite:
        return [False] * len(values)
    best = max(finite) if higher else min(finite)
    return [bool(v is not None and isinstance(v, (int, float))
                 and math.isfinite(float(v)) and float(v) == float(best)) for v in values]


def _read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def _num(s: Any) -> float | None:
    if s is None or s == "":
        return None
    try:
        x = float(s)
    except Exception:
        return None
    return x if math.isfinite(x) else None


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
COLORS = {
    "astra": "#1f77b4", "nebula": "#ff7f0e", "praat": "#2ca02c",
    "dio": "#d62728", "rapt": "#9467bd", "swipe": "#8c564b", "shs": "#e377c2",
}
MARKERS = {"astra": "o", "nebula": "s", "praat": "^", "dio": "D",
           "rapt": "v", "swipe": "P", "shs": "X"}
LINESTYLES = {"astra": "-", "nebula": "--", "praat": "-.", "dio": ":",
              "rapt": "-", "swipe": "--", "shs": "-."}


def _setup_matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.titlesize": 11, "axes.labelsize": 10,
        "legend.fontsize": 8.5, "figure.dpi": 160,
        "savefig.dpi": 220, "axes.grid": True, "grid.alpha": 0.28,
        "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
        "svg.fonttype": "path",
    })
    return plt


def _style(t: str, order: list[str]) -> dict:
    return {
        "color": COLORS.get(t, "#333333"),
        "marker": MARKERS.get(t, "o"),
        "linestyle": LINESTYLES.get(t, "-"),
        "linewidth": 1.8 if t == "astra" else 1.4,
        "markersize": 5.2,
        "label": display(t),
    }


def make_figures(summary: dict, tables_dir: Path, fig_dir: Path) -> dict[str, str]:
    plt = _setup_matplotlib()
    fig_dir.mkdir(parents=True, exist_ok=True)
    order = summary["order"]
    cond = summary["conditions_by_tracker"]
    paths: dict[str, str] = {}

    # ---- Figure 1: geometric equivariance curves -------------------------
    rate_conditions = [c for c in summary["conditions"] if c["kind"] == "rate"]
    cps = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9",
           "#7F7F7F", "#8C564B", "#B22222", "#4B0082", "#00838F", "#9ACD32"]
    fig, axes = plt.subplots(2, 1, figsize=(8.4, 7.4), sharex=True,
                             constrained_layout=True)
    for idx, metric, ylabel in [
        (0, "e2e_50_pct", "End-to-end consistent @ 50 cents (%)"),
        (1, "conditional_50_pct", "Pitch agreement @ 50 cents, both voiced (%)"),
    ]:
        ax = axes[idx]
        for i, t in enumerate(order):
            xs = [c["semitones"] for c in rate_conditions]
            ys = [cond[t][c["id"]][metric] for c in rate_conditions]
            ax.plot(xs, ys, label=display(t), color=cps[i % len(cps)],
                    marker="o", markersize=4.5, linewidth=1.6)
        ax.set_ylabel(ylabel)
        ax.set_xticks([c["semitones"] for c in rate_conditions])
        ax.set_xticklabels([f"{int(s):+d}" for s in [c["semitones"] for c in rate_conditions]])
        ax.set_title("A. End-to-end consistency" if idx == 0 else "B. Conditional pitch consistency")
        ax.set_ylim(-2, 103)
    axes[1].set_xlabel("Playback-rate shift (semitones; direct resampling)")
    axes[0].legend(ncol=4, loc="lower center", frameon=False, fontsize=8.0)
    for suffix in ("png", "svg"):
        p = fig_dir / f"fig1_geometric_equivariance.{suffix}"
        fig.savefig(p)
        paths[p.name] = str(p)
    plt.close(fig)

    # ---- Figure 2: interference stability faceted curves -----------------
    fig, axes = plt.subplots(2, 2, figsize=(10.0, 7.2), sharex=True, sharey=True,
                             constrained_layout=True)
    for ax, typ in zip(axes.ravel(), config.INTERFERENCE_TYPES):
        ids = [c["id"] for c in summary["conditions"] if c["interference_type"] == typ]
        ids = sorted(ids, key=lambda x: -config.CONDITION_BY_ID[x].tbr_db)
        xs = [config.CONDITION_BY_ID[c].tbr_db for c in ids]
        for i, t in enumerate(order):
            ys = [cond[t][c]["e2e_50_pct"] for c in ids]
            ax.plot(xs, ys, label=display(t), color=cps[i % len(cps)],
                    marker="o", markersize=4.2, linewidth=1.5)
        ax.set_title(config.INTERFERENCE_TYPE_LABELS[typ])
        ax.set_ylim(-2, 103)
        ax.set_xticks(xs)
    for ax in axes[1]:
        ax.set_xlabel("Target-to-background ratio (dB), RMS ratio over clip")
    for ax in axes[:, 0]:
        ax.set_ylabel("End-to-end consistent @ 50 cents (%)")
    axes[0, 0].legend(ncol=2, frameon=False, fontsize=8.0, loc="lower left")
    fig.suptitle("Interference stability: agreement with each tracker's own clean output",
                 fontsize=12)
    for suffix in ("png", "svg"):
        p = fig_dir / f"fig2_interference_curves.{suffix}"
        fig.savefig(p)
        paths[p.name] = str(p)
    plt.close(fig)

    # ---- Figure 3: headline dot plot with 95% CI -------------------------
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4), sharey=True,
                             constrained_layout=True)
    for ax, suite, title in zip(axes, ["pcb", "gei", "isi"],
                                ["PCB Score (balanced)", "GEI (geometric)", "ISI (interference)"]):
        for row_i, t in enumerate(order):
            idx = summary["suite_indices"][t][suite]
            val = idx["value_pct"]
            ci = idx.get("ci95_pct")
            col = cps[order.index(t) % len(cps)]
            y = len(order) - 1 - row_i
            if ci:
                ax.plot([ci[0], ci[1]], [y, y], color=col, linewidth=3.0, alpha=0.35,
                        solid_capstyle="round")
            ax.plot([val], [y], marker="o", markersize=7.0, color=col, linestyle="none")
            ax.text(min(100.8, (ci[1] if ci else val) + 0.8), y, f"{val:.1f}",
                    va="center", fontsize=8.2, color="#222222")
        ax.set_title(title)
        ax.set_xlim(0, 108)
        ax.set_xlabel("Consistency rate (%)")
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels([display(t) for t in reversed(order)])
        ax.set_ylim(-0.6, len(order) - 0.4)
    for suffix in ("png", "svg"):
        p = fig_dir / f"fig3_suite_scores.{suffix}"
        fig.savefig(p)
        paths[p.name] = str(p)
    plt.close(fig)
    return paths


# ---------------------------------------------------------------------------
# Markdown tables / report
# ---------------------------------------------------------------------------
def _num_word(n: int) -> str:
    return {6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve"}.get(int(n), str(n))


def _leaderboard(summary: dict) -> tuple[list[list[str]], list[str]]:
    order = summary["order"]
    ci = summary["suite_indices"]
    clean = summary["clean_control"]
    rows = []
    for i, t in enumerate(order):
        def cell(suite: str, with_ci: bool = True) -> str:
            v = ci[t][suite]["value_pct"]
            c = ci[t][suite].get("ci95_pct")
            if with_ci and c:
                return f"{v:.2f} [{c[0]:.2f}, {c[1]:.2f}]"
            return f"{v:.2f}"
        rows.append([
            f"{i + 1}", display(t), cell("pcb"), cell("gei"), cell("isi"),
            f"{ci[t]['rate']['value_pct']:.1f}", f"{ci[t]['reverse']['value_pct']:.1f}",
            f"{ci[t]['noise']['value_pct']:.1f}", f"{ci[t]['speech']['value_pct']:.1f}",
            f"{ci[t]['music']['value_pct']:.1f}",
            f"{clean[t]['clean_voiced_coverage_pct']:.1f}",
        ])
    header = ["#", "Tracker", "PCB Score [95% CI]", "GEI [95% CI]", "ISI [95% CI]",
              "Rate avg", "Reversal", "Noise avg", "Speech", "Music", "Clean voiced coverage"]
    return rows, header


def _condition_table(summary: dict, condition_ids: tuple[str, ...] | list[str],
                     metric: str = "e2e_50_pct", digits: int = 1) -> list[list[str]]:
    order = summary["order"]
    cond = summary["conditions_by_tracker"]
    header = ["Tracker"] + [config.CONDITION_BY_ID[c].label for c in condition_ids]
    rows = []
    for t in order:
        vals = [cond[t][c].get(metric) for c in condition_ids]
        best = winner_mark(vals, True)
        rows.append([display(t)] + [
            (f"**{fnum(v, digits)}**" if b and v is not None else fnum(v, digits))
            for v, b in zip(vals, best)])
    return [header] + rows


def _build_markdown(summary: dict, fig_links: dict[str, str], results_dir: Path) -> str:
    order = summary["order"]
    cond = summary["conditions_by_tracker"]
    indices = summary["suite_indices"]
    clean = summary["clean_control"]
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = []
    A = lines.append
    A(f"# Pitch Consistency Benchmark — Report (v{__version__})")
    A("")
    A(f"*Generated {now} from the frozen result cells in `results/`.*")
    A("")
    A("> **What this benchmark measures.** PCB measures **consistency / equivariance**, not pitch accuracy. "
      "It asks whether a tracker's own clean output is transported according to known physical laws when the "
      "audio is directly resampled or reversed, and whether that output stays stable when noise, competing "
      "speech or instrumental music is added. No reference pitch labels are used for scoring. The benchmark "
      "reuses only the official clean test audio of lars76/pitch-benchmark v2.1. "
      "An extractor that is stably wrong (for example, all-unvoiced or constant) can look consistent; "
      "clean voiced coverage is reported separately and degenerate no-output trackers are flagged, but "
      "PCB is a complement to, not a replacement for, an annotated accuracy benchmark.")
    A("")
    A("## Abstract")
    A("")
    A("We introduce an annotation-free **metamorphic consistency benchmark** built on the 251 clean test clips "
      "(10 corpora, 27.3 min, 16 kHz mono) of pitch-benchmark v2.1. Direct band-limited resampling (six symmetric "
      "playback-rate shifts) and time reversal probe mathematical equivariance of a tracker's own F0 trajectory; "
      "additive white/pink noise, competing speech and instrumental accompaniment at five target-to-background "
      "ratios probe stability under interference. " + _num_word(len(order)) + " publicly available trackers covering neural, probabilistic "
      "and classical signal-processing families are evaluated at fixed provider/default operating points. "
      f"The co-headline **PCB Score** is the balanced mean of the Geometric Equivariance Index (GEI) and the "
      f"Interference Stability Index (ISI), with paired clip-cluster bootstrap 95% confidence intervals "
      f"({summary['bootstrap']['n_boot']:,} replicates) and multiple-comparison-adjusted pairwise dominance.")
    A("")
    A("## Results at a glance")
    A("")
    rows, header = _leaderboard(summary)
    A(md_table(rows, header))
    A("")
    A("All scores are percentages (higher is better). **PCB = 0.5·GEI + 0.5·ISI**; GEI averages the nine "
      "geometric probes (six rate shifts, reversal, two reversal×rate probes); ISI averages the 20 interference "
      "cells (4 interference types × 5 TBR levels). Rate/reversal/noise/speech/music columns are arithmetic means "
      "of their respective E2E@50 condition rates. CI: 95% percentile interval from paired clip-cluster bootstrap. "
      "**Clean voiced coverage** is the percentage of valid clean frames on which a tracker emits voiced pitch; "
      "it is an activity diagnostic, not an accuracy measure, and is not part of the score.")
    A("")
    A("**End-to-end consistency @50c (E2E@50, primary endpoint).** For a probe $T$ with output $E(Tx)$ and "
      "baseline $E(x)$, E2E@50 is the fraction of clean baseline voiced frames (inside the shared pitch domain) "
      "whose transported expected trajectory is matched by the probe output both in voicing and frequency within "
      "50 cents. Dropped voicing counts as failure. This single endpoint therefore penalises pitch drift, octave "
      "changes and voicing instability together. Conditional pitch agreement among jointly voiced frames, "
      "voiced retention, unvoiced retention and octave-inconsistency rates are reported in the diagnostic tables.")
    A("")
    A("### Headline figures")
    A("")
    for key, title in [("fig3_suite_scores.png", "Headline indices with paired-bootstrap 95% CI"),
                       ("fig1_geometric_equivariance.png", "Geometric equivariance vs playback-rate shift"),
                       ("fig2_interference_curves.png", "Interference stability curves")]:
        A(f"![{title}](figures/{key})")
        A("")

    # ---------------- Key observations computed from results ----------------
    A("## Key observations")
    A("")
    pcb_vals = [indices[t]["pcb"]["value_pct"] for t in order]
    headline_order = " > ".join(
        f"{display(t)} ({indices[t]['pcb']['value_pct']:.2f})" for t in order)
    A(f"- **Headline.** {headline_order} on the balanced PCB Score. "
      f"The spread from best to worst is {max(pcb_vals) - min(pcb_vals):.1f} percentage points.")
    dom = summary.get("dominance", {})
    if dom and "pcb" in dom:
        for pair, v in dom["pcb"]["pairs"].items():
            a, b = pair.split("|")
            verdict = (f"**{display(a)} beats {display(b)}**" if v["significant"] and v["diff_pp"] > 0
                       else (f"**{display(b)} beats {display(a)}**" if v["significant"] else "not resolved"))
            A(f"  - {display(a)} vs {display(b)}: Δ = {signed(v['diff_pp'])} pp; "
              f"simultaneous interval [{signed(v['simultaneous_low_pp'])}, {signed(v['simultaneous_high_pp'])}] pp; {verdict}.")
    # Best/worst per major axis
    for suite, label in [("gei", "geometric equivariance"), ("reverse", "time reversal"),
                         ("noise", "noise stability"), ("speech", "competing-speech stability"),
                         ("music", "instrumental-accompaniment stability"), ("isi", "interference stability")]:
        best_t = max(order, key=lambda t: indices[t][suite]["value_pct"])
        worst_t = min(order, key=lambda t: indices[t][suite]["value_pct"])
        A(f"- **{label.capitalize()}**: best {display(best_t)} ({indices[best_t][suite]['value_pct']:.1f}% E2E@50); "
          f"lowest {display(worst_t)} ({indices[worst_t][suite]['value_pct']:.1f}%).")
    # Largest rate drop per tracker
    A("")
    A("### What the curves show")
    A("")
    rate_conds = [c for c in summary["conditions"] if c["kind"] == "rate"]
    for t in order:
        vals = [cond[t][c["id"]]["e2e_50_pct"] for c in rate_conds]
        rev = cond[t]["reverse"]["e2e_50_pct"]
        A(f"- **{display(t)}**: rate-shift E2E@50 ranges {min(vals):.1f}–{max(vals):.1f}% "
          f"(all six shifts); reversal {rev:.1f}%; "
          f"noise avg {indices[t]['noise']['value_pct']:.1f}%, speech {indices[t]['speech']['value_pct']:.1f}%, "
          f"music {indices[t]['music']['value_pct']:.1f}%. Clean voiced coverage {clean[t]['clean_voiced_coverage_pct']:.1f}%.")
    A("")
    worst_tbr = config.TBR_LEVELS_DB[-1]
    A(f"At the lowest target-to-background ratio ({worst_tbr:+g} dB), mean E2E@50 across trackers by interference family: " +
      ", ".join(f"{config.INTERFERENCE_TYPE_LABELS[typ]} {np.mean([cond[t][f'{typ}_m{-worst_tbr}' if worst_tbr < 0 else f'{typ}_{worst_tbr}']['e2e_50_pct'] for t in order]):.1f}%"
                for typ in config.INTERFERENCE_TYPES) + ".")
    A("")

    # ---------------- Geometric tables ----------------
    A("## 1. Geometric equivariance")
    A("")
    A("Direct resampling by playback factor $r=2^{s/12}$ defines $y(t)=x(rt)$: every frequency and F0 scales by "
      "$r$, duration by $1/r$, and the expected tracked trajectory is $f_y(t/r)\\approx r f_x(t)$ on the clean "
      "frame times $t$. Time reversal defines $y[n]=x[N-1-n]$ with $f_y(t)\\approx f_x(T_{\\rm rev}-t)$ and "
      "unchanged frequency. Frames within 100 ms of either edge are excluded. Residual "
      "$\\delta=1200\\log_2(f_{\\rm aug}/(r f_{\\rm clean}))$ is measured on jointly voiced frames; "
      "|δ|<50 cents is a pitch-consistent frame. Rate shifts use rational polyphase approximations of "
      "$2^{s/12}$ (denominator ≤ 500); actual factors are recorded in each cell.")
    A("")
    A("### 1.1 Rate curve — E2E@50 (%)")
    ids = [c["id"] for c in rate_conds]
    header = ["Tracker"] + [f"{int(config.CONDITION_BY_ID[c].semitones):+d} st" for c in ids] + ["Mean"]
    rows = []
    for t in order:
        vals = [cond[t][c]["e2e_50_pct"] for c in ids]
        best = winner_mark(vals, True)
        rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)] +
                    [f"{indices[t]['rate']['value_pct']:.1f}"])
    A(md_table(rows, header))
    A("")
    A("### 1.2 Reversal and reversal×rate — E2E@50 (%)")
    rid = list(config.REVERSE_IDS) + list(config.REVERSE_RATE_IDS)
    rows = []
    for t in order:
        vals = [cond[t][c]["e2e_50_pct"] for c in rid]
        best = winner_mark(vals, True)
        rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)])
    A(md_table(rows, ["Tracker"] + [config.CONDITION_BY_ID[c].label for c in rid]))
    A("")
    A("### 1.3 Conditional pitch agreement @50c, both voiced (%)")
    header = ["Tracker"] + [config.CONDITION_BY_ID[c].label for c in ids] + ["Reversal"]
    rows = []
    for t in order:
        vals = [cond[t][c]["conditional_50_pct"] for c in ids] + [cond[t]["reverse"]["conditional_50_pct"]]
        best = winner_mark(vals, True)
        rows.append([display(t)] + [(f"**{v:.2f}**" if b else f"{v:.2f}") for v, b in zip(vals, best)])
    A(md_table(rows, header))
    A("")
    A("### 1.4 Voiced retention (%) and unvoiced retention (%)")
    for field, title in [("voiced_retention_pct", "Voiced frames retained after probe"),
                         ("unvoiced_retention_pct", "Unvoiced frames that stay unvoiced")]:
        header = ["Tracker"] + [config.CONDITION_BY_ID[c].label for c in ids] + ["Reversal"]
        rows = []
        for t in order:
            vals = [cond[t][c][field] for c in ids] + [cond[t]["reverse"][field]]
            best = winner_mark(vals, True)
            rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)])
        A(f"**{title}**")
        A("")
        A(md_table(rows, header))
        A("")
    A("### 1.5 Rate curve — median absolute residual among jointly voiced frames (cents)")
    header = ["Tracker"] + [f"{int(config.CONDITION_BY_ID[c].semitones):+d} st" for c in ids] + ["Reversal"]
    rows = []
    for t in order:
        vals = [cond[t][c]["median_abs_cents"] for c in ids] + [cond[t]["reverse"]["median_abs_cents"]]
        best = winner_mark(vals, False)
        rows.append([display(t)] + [(f"**{fnum(v, 2)}**" if b else fnum(v, 2)) for v, b in zip(vals, best)])
    A(md_table(rows, header))
    A("")
    A("*Median |δ| is first computed per source clip and then averaged equally over clips (clip-macro).*")
    A("")
    A("### 1.6 Reversal×rate conditional agreement and octave inconsistency")
    header = ["Tracker"] + [config.CONDITION_BY_ID[c].label for c in config.REVERSE_RATE_IDS]
    rows = []
    for t in order:
        vals = [cond[t][c]["conditional_50_pct"] for c in config.REVERSE_RATE_IDS]
        best = winner_mark(vals, True)
        rows.append([display(t)] + [(f"**{v:.2f}**" if b else f"{v:.2f}") for v, b in zip(vals, best)])
    A("**Conditional pitch agreement @50c, both voiced (%)**")
    A("")
    A(md_table(rows, header))
    A("")
    rows = []
    for t in order:
        vals = [cond[t][c]["octave_up_pct"] + cond[t][c]["octave_down_pct"] for c in config.REVERSE_RATE_IDS]
        best = winner_mark(vals, False)
        rows.append([display(t)] + [(f"**{v:.2f}**" if b else f"{v:.2f}") for v, b in zip(vals, best)])
    A("**Octave inconsistency rate among jointly voiced frames (%) = P(1100≤δ≤1300) + P(−1300≤δ≤−1100)**")
    A("")
    A(md_table(rows, header))
    A("")

    # ---------------- Interference tables ----------------
    A("## 2. Interference stability")
    A("")
    A("For additive interference the target clean waveform is $x$ and the source clip is the interference donor pool "
      "from the same official dataset. $y=x+\\alpha b$ with 20log10(rms(x)/rms(αb))=TBR over the whole clip; "
      "one global peak-guard gain is applied only if |y| would exceed 0.999. Target F0 is unchanged by addition, "
      "so the expected track remains the tracker's own clean output at the same original frame times. "
      "This axis is therefore **stability/drift relative to the clean baseline**, not an exact analytic label "
      "transport; the baseline output is the reference by construction. TBR levels: "
      f"{', '.join(f'{x:+g}' for x in config.TBR_LEVELS_DB)} dB. Interference beds are paired across levels: "
      "the same per-clip noise seed or donor crop is scaled to each TBR.")
    A("")
    A("Noise: white Gaussian and 1/f pink (unit RMS after DC removal). Competing speech: real speech from the "
      "official speech corpora, excluding the target's own corpus. Instrumental accompaniment: two real "
      "clean instrumental recordings (Bach10Synth + URMP, excluding the target clip if present), RMS-equal "
      "summed into a two-line accompaniment bed. RNG seeds are SHA-256 of stable identifiers; donors require no new "
      "annotations.")
    A("")
    for typ in config.INTERFERENCE_TYPES:
        cids = sorted([c["id"] for c in summary["conditions"] if c["interference_type"] == typ],
                      key=lambda c: -config.CONDITION_BY_ID[c].tbr_db)
        A(f"### 2.{config.INTERFERENCE_TYPES.index(typ) + 1} {config.INTERFERENCE_TYPE_LABELS[typ]} — E2E@50 (%)")
        A("")
        header = ["Tracker"] + [f"{config.CONDITION_BY_ID[c].tbr_db:+g} dB" for c in cids] + ["Mean"]
        rows = []
        for t in order:
            vals = [cond[t][c]["e2e_50_pct"] for c in cids]
            best = winner_mark(vals, True)
            rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)] +
                        [f"{indices[t][{'white':'noise','pink':'noise','speech':'speech','music':'music'}[typ]]['value_pct']:.1f}"])
        A(md_table(rows, header))
        A("")
    A("### 2.5 Aggregate interference scores by type (E2E@50, %)")
    rows = []
    for t in order:
        vals = [indices[t][s]["value_pct"] for s in ("noise", "speech", "music", "isi")]
        best = winner_mark(vals, True)
        rows.append([display(t)] + [(f"**{v:.2f}**" if b else f"{v:.2f}") for v, b in zip(vals, best)])
    A(md_table(rows, ["Tracker", "Noise (white+pink avg)", "Competing speech", "Instrumental music",
                      "ISI (all 20 cells)"]))
    A("")
    A("### 2.6 Conditional pitch agreement @50c among jointly voiced frames — interference")
    A("")
    for typ in config.INTERFERENCE_TYPES:
        cids = sorted([c["id"] for c in summary["conditions"] if c["interference_type"] == typ],
                      key=lambda c: -config.CONDITION_BY_ID[c].tbr_db)
        header = ["Tracker"] + [f"{config.CONDITION_BY_ID[c].tbr_db:+g} dB" for c in cids]
        rows = []
        for t in order:
            vals = [cond[t][c]["conditional_50_pct"] for c in cids]
            best = winner_mark(vals, True)
            rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)])
        A(f"**{config.INTERFERENCE_TYPE_LABELS[typ]}**")
        A("")
        A(md_table(rows, header))
        A("")
    A("### 2.7 Voiced retention under interference (%)")
    A("")
    for typ in config.INTERFERENCE_TYPES:
        cids = sorted([c["id"] for c in summary["conditions"] if c["interference_type"] == typ],
                      key=lambda c: -config.CONDITION_BY_ID[c].tbr_db)
        header = ["Tracker"] + [f"{config.CONDITION_BY_ID[c].tbr_db:+g} dB" for c in cids] + ["Mean"]
        rows = []
        for t in order:
            vals = [cond[t][c]["voiced_retention_pct"] for c in cids]
            best = winner_mark(vals, True)
            mean = np.mean(vals) if all(v is not None for v in vals) else None
            rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)] +
                        [fnum(mean, 1)])
        A(f"**{config.INTERFERENCE_TYPE_LABELS[typ]}**")
        A("")
        A(md_table(rows, header))
        A("")

    # ---------------- Diagnostics ----------------
    A("## 3. Diagnostics")
    A("")
    A("### 3.1 Operating points and clean control")
    A("")
    rows = []
    for t in order:
        m = TRACKER_METADATA[t]
        rows.append([display(t), m.family, m.operating_point,
                     f"{clean[t]['clean_voiced_coverage_pct']:.1f}%",
                     f"{clean[t]['clean_voiced_clips_pct']:.1f}%",
                     fnum(clean[t]["overall"].get("conditional_50_pct"), 1)])
    A(md_table(rows, ["Tracker", "Family", "Fixed operating point", "Clean voiced coverage",
                      "Clips with ≥1 voiced frame", "Clean control E2E@50"]))
    A("")
    A("*Clean control is the identity probe E(x) vs E(x) and is a pipeline sanity check (100% by construction); "
      "it is not part of any scored index.*")
    A("")
    A("### 3.2 Error shape across all probes (diagnostic)")
    A("")
    A("*The next table pools diagnostics only across the 9 geometric + 20 interference E2E cells; residual "
      "quantiles are clip-macro means. These columns are not the headline score.*")
    A("")
    rows = []
    for t in order:
        allc = [cond[t][c["id"]] for c in summary["conditions"]]
        def wmean(key):
            vals = [c.get(key) for c in allc if c.get(key) is not None]
            return float(np.mean(vals)) if vals else None
        rows.append([
            display(t),
            fnum(wmean("conditional_50_pct"), 2), fnum(wmean("voiced_retention_pct"), 1),
            fnum(wmean("unvoiced_retention_pct"), 1), fnum(wmean("voicing_agreement_pct"), 1),
            fnum(wmean("median_abs_cents"), 2), fnum(wmean("p95_abs_cents"), 1),
            fnum(wmean("mean_signed_cents"), 2),
            fnum(np.mean([c["octave_up_pct"] + c["octave_down_pct"] for c in allc]), 2),
        ])
    A(md_table(rows, ["Tracker", "Cond. @50c (%)", "Voiced retention (%)", "Unvoiced retention (%)",
                      "Voicing agreement (%)", "Median \\|δ\\| (c)", "P95 \\|δ\\| (c)", "Signed bias (c)",
                      "Octave inconsistency (%)"]))
    A("")
    A("### 3.3 Per-corpus PCB Score (%)")
    corpora = sorted(summary["source_summary"]["test_clips"])
    rows = []
    for t in order:
        vals = []
        for c in corpora:
            gei = np.mean([summary["corpus_by_tracker"][t][c][x]["e2e_50_pct"] for x in config.GEOMETRY_IDS])
            isi = np.mean([summary["corpus_by_tracker"][t][c][x]["e2e_50_pct"] for x in config.INTERFERENCE_IDS])
            vals.append(0.5 * (gei + isi))
        best = winner_mark(vals, True)
        rows.append([display(t)] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)])
    A(md_table(rows, ["Tracker"] + corpora))
    A("")
    A("### 3.4 Per-corpus geometric vs interference indices (%)")
    rows = []
    for t in order:
        for c in corpora:
            gei = np.mean([summary["corpus_by_tracker"][t][c][x]["e2e_50_pct"] for x in config.GEOMETRY_IDS])
            isi = np.mean([summary["corpus_by_tracker"][t][c][x]["e2e_50_pct"] for x in config.INTERFERENCE_IDS])
            rows.append([display(t), c, f"{gei:.1f}", f"{isi:.1f}"])
    A(md_table(rows, ["Tracker", "Corpus", "GEI (%)", "ISI (%)"]))
    A("")
    A("### 3.5 Range exclusions and clips")
    A("")
    rows = []
    for t in order:
        worst_excl = 0.0
        worst_cond = ""
        for c in summary["conditions"]:
            v = cond[t][c["id"]]["n_range_excluded_pct_of_voiced"]
            if v is not None and v > worst_excl:
                worst_excl, worst_cond = v, c["label"]
        rows.append([display(t), f"{worst_excl:.2f}%", worst_cond or "–",
                     str(clean[t]["clean_ref_frames"])])
    A(md_table(rows, ["Tracker", "Max range-excluded % of baseline voiced (any probe)",
                      "Worst probe", "Clean in-domain voiced frames"]))
    A("")
    A("Frames whose clean trajectory, after applying the probe's exact rate factor, falls outside the common "
      f"pitch domain 32.7–1200 Hz are excluded from the rate denominator; the table shows the maximum exclusion. "
      "This is the only source of a reduced denominator; no clip is removed.")
    A("")

    # ---------------- Statistics ----------------
    A("## 4. Statistical analysis")
    A("")
    A(f"- **Bootstrap**: {summary['bootstrap']['n_boot']:,} paired cluster-bootstrap replicates, resampling "
      "source clips with replacement within each of the 10 corpora; the same draws are used for every tracker "
      "and every condition (common random numbers). Confidence intervals are 2.5–97.5 percentiles of the "
      "replicate distribution of each index.")
    A("- **Pairwise dominance**: for every pair of trackers the bootstrap distribution of the index difference is "
      "studentised; the critical value is the 95th percentile of the maximum absolute studentised difference "
      "across all pairs (single-step max-|t| adjustment, family-wise α=0.05). Intervals excluding zero are "
      "reported as significant; ties or unresolved differences are left as undetermined.")
    A("")
    if dom:
        A("### 4.1 PCB Score pairwise comparison")
        A("")
        rows = []
        for pair, v in dom["pcb"]["pairs"].items():
            a, b = pair.split("|")
            verdict = ("first better" if v["first_better"] else
                       ("second better" if v["second_better"] else "undetermined"))
            rows.append([f"{display(a)} − {display(b)}", signed(v["diff_pp"]),
                         f"[{signed(v['simultaneous_low_pp'])}, {signed(v['simultaneous_high_pp'])}]",
                         "yes" if v["significant"] else "no", verdict])
        A(md_table(rows, ["Pair", "Δ (pp)", "95% simultaneous interval (pp)", "Significant", "Verdict"],
                   ["---", "---:", "---:", "---", "---"]))
        A("")
        A("### 4.2 Dominance summary per index")
        A("")
        rows = []
        for t in order:
            row = [display(t)]
            for suite in ("pcb", "gei", "isi"):
                tot = dom[suite]["totals"][t]
                row.append(f"{tot['beats']} / {tot['loses_to']} / {tot['undetermined']}")
            rows.append(row)
        A(md_table(rows, ["Tracker", "PCB beats / loses to / undetermined",
                          "GEI beats / loses to / undetermined", "ISI beats / loses to / undetermined"]))
        A("")
        A("*Values count other trackers; full pairwise table is in `results/tables/pairwise.csv`.*")
        A("")

    # ---------------- Methods ----------------
    A("## 5. Method")
    A("")
    A("### 5.1 Source data")
    A("")
    A(f"- **Dataset**: clean test split `test/audio/identity` of lars76/pitch-benchmark v2.1 "
      f"(`eval.tar`), {summary['source_summary']['clips']} FLAC clips across 10 corpora, "
      f"{summary['source_summary']['audio_seconds']:.1f} s ({summary['source_summary']['audio_seconds'] / 60:.1f} min), "
      "16 kHz mono. The official dataset is licensed CC BY-NC-SA 4.0 for research use. PCB stores only a "
      "manifest of relative paths, SHA-256 hashes and durations; it does not redistribute the audio.")
    A(f"- **Manifest digest**: `{summary['manifest_digest']}`.")
    A("- **No reference annotations are used for any score**: no pitch or voiced labels are loaded by the "
      "consistency runner or scorer.")
    A("")
    corpora = sorted(summary["source_summary"]["test_clips"])
    # read actual corpus durations from manifest
    man = json.loads((default_project_root() / "data" / "source_manifest.json").read_text(encoding="utf-8"))
    rows = [[c, man["corpora"][c]["clips"], f"{man['corpora'][c]['audio_seconds']:.1f}",
             f"{man['corpora'][c]['audio_seconds'] / man['corpora'][c]['clips']:.2f}"] for c in corpora]
    A(md_table(rows, ["Corpus", "Test clips", "Audio (s)", "Mean clip length (s)"]))
    A("")
    A("### 5.2 Trackers and fixed operating points")
    A("")
    rows = []
    for t in order:
        m = TRACKER_METADATA[t]
        rows.append([display(t), m.family, m.release, m.operating_point, m.source])
    A(md_table(rows, ["Tracker", "Family", "Release / source", "Operating point", "Implementation notes"]))
    A("")
    A("Classical trackers are the unmodified official pitch-benchmark v2.1 wrappers configured with the union "
      "search range 32.7–1200 Hz and official default confidence thresholds. Neural outputs are aligned to the "
      "shared 16 ms grid with the official linear-in-cents pitch / linear confidence rule (nearest-neighbour "
      "for Nebula's binary voicing flag) and clipped to the same 32.7–1200 Hz domain. No per-condition threshold "
      "tuning is performed. The default thresholds are fixed a priori from provider/official defaults; none is "
      "selected using the consistency score.")
    A("")
    A("### 5.3 Probe definitions")
    A("")
    A("| Probe family | Definition | Expected relation on baseline trajectory |")
    A("|---|---|---|")
    A("| Rate shift $R_r$ | Direct band-limited polyphase resampling (scipy.signal.resample_poly, float64), "
      "playback rate $r=2^{s/12}$ approximated by a rational $p/q$; $s\\in\\{-4,-2,-1,+1,+2,+4\\}$ semitones | "
      "$f_{R_r x}(t/r)=r f_x(t)$, voicing unchanged, duration $1/r$ |")
    A("| Reversal $J$ | Exact sample reversal $Jx[n]=x[N-1-n]$ | "
      "$f_{Jx}(t)=f_x(T_{\\rm rev}-t)$, $T_{\\rm rev}=(N-1)/f_s$ |")
    A("| Reversal×rate $R_rJ$ | Reverse exact, then direct resample ($s\\in\\{-2,+2\\}$) | "
      "$f_{R_rJx}(t/r)=r f_x(T_{\\rm rev}-t)$ |")
    A("| White / pink noise | Additive synthetic noise at TBR levels | target F0 unchanged; stability vs own clean output |")
    A("| Competing speech | Single real speech donor from a different official speech corpus | same |")
    A("| Instrumental accompaniment | RMS-equal sum of two real instrumental recordings (Bach10Synth + URMP) | same |")
    A("")
    A("All probes use 16 kHz mono audio and an additive interference definition "
      "$20\\log_{10}(\\mathrm{rms}(x)/\\mathrm{rms}(\\alpha b))=\\mathrm{TBR}$ over the whole clip. "
      "Interference TBR values are +20, +10, +5, 0, −5 dB. The same per-clip noise seed or donor crop is reused "
      "across TBR levels (paired dose–response). A global peak-guard gain is applied to the mixture only when "
      "needed to stay below 0.999 full scale. Direct resampling changes pitch, tempo, formants and vibrato rate "
      "together (tape/chipmunk effect); this is deliberate (no WSOLA/phase-vocoder artefacts) and is an "
      "out-of-distribution stress axis, not a model of natural singing. Reversal creates non-physiological "
      "time-reversed phonation; it is a diagnostic of temporal equivariance, especially for causal/streaming "
      "systems, not a naturalness claim.")
    A("")
    A("### 5.4 Metrics")
    A("")
    A("For clean frame times $t_j=0.016j$ s inside the 100 ms edge guard:")
    A("")
    A("- Baseline expected pitch at $t$: $f_x(t)$ forward, $f_x(T_{\\rm rev}-t)$ for reversed probes, multiplied "
      "by the exact rational rate $r$; expected voicing is the baseline voicing at the mapped time. "
      "Trajectories are sampled with the official rule: log-frequency linear interpolation between voiced "
      "neighbours, otherwise nearest voiced frame, 0 if nearest is unvoiced.")
    A("- Probe output is queried at $t/r$. Only baseline voiced frames whose expected pitch lies inside "
      "[32.7, 1200] Hz contribute to the primary denominator $N_{\\rm ref}$. Frames where the expected pitch is "
      "outside this shared domain are excluded and reported as range-excluded.")
    A("- Residual $\\delta=1200\\log_2(f_{\\rm aug}/(r f_{\\rm clean}))$ in cents; a frame is pitch-consistent if "
      "$|\\delta|<50$. **E2E@50** = $100\\cdot N(\\text{baseline voiced, probe voiced, }|\\delta|<50)/N_{\\rm ref}$. "
      "A voiced dropout always counts as failure.")
    A("- Secondary diagnostics: conditional agreement among jointly voiced frames; voiced retention; unvoiced "
      "retention and false activation; voicing agreement; clip-macro median/p90/p95 |δ|, mean absolute and signed "
      "cent error; octave-inconsistency rate (δ in [1100,1300] up or [−1300,−1100] down).")
    A("- **Indices**: GEI = mean E2E@50 over 9 geometric conditions; ISI = mean over 20 interference cells; "
      "PCB Score = (GEI+ISI)/2. Within each condition, frame counts are pooled per corpus and the ten corpora are "
      "averaged equally, matching the official benchmark's equal-corpus macro convention. Consequently all "
      "analyses are paired on the same source clips, conditions and corpora for every tracker.")
    A("")
    A("### 5.5 Interference donor construction")
    A("")
    A("- **White noise**: standard normal draws from NumPy PCG64, mean-centred, unit RMS.")
    A("- **Pink noise**: white Gaussian input multiplied in the frequency domain by $1/\\sqrt{f}$ (PSD $\\propto1/f$), "
      "DC zeroed, inverse FFT, mean-centred, unit RMS.")
    A("- **Competing speech**: candidates are all clean test clips from AVID, APLAWD, FDA, KEELE, OSFGlottis and SVD "
      "except clips from the target's own corpus; a donor at least as long as the target is chosen by a PCG64 RNG "
      "seeded from the target key's SHA-256 digest, and a random contiguous crop of target length is taken. "
      "If no long donor exists, a cyclic tiling with 20 ms raised-cosine joins is used.")
    A("- **Instrumental accompaniment**: one donor from Bach10Synth and one from URMP (excluding the target clip if "
      "it belongs to that corpus), same selection/crop rule, each normalised to unit RMS and summed; the two-line "
      "bed is normalised to unit RMS before TBR scaling.")
    A("- Exact seeds, donors, crops and levels are deterministic functions of the manifest key, interference type "
      "and code version; all public code is in `pcb/transforms.py`.")
    A("")
    A("### 5.6 Failure handling and reproducibility")
    A("")
    A(f"- All {len(order)} evaluated trackers completed all 30 cells (clean control + 29 probes) with zero clip errors; "
      "each of the 251 source clips is scored against its own clean baseline in every probe.")
    A("- Result cells are written atomically as JSON; runs resume from completed cells. Commands are provided "
      "in `scripts/run_full.ps1` and `README.md`; Python/library versions are recorded in `environment.json`.")
    A(f"- Unit tests cover frequency scaling, exact reversal, deterministic unit-RMS noise beds, TBR calibration, "
      "metric algebra, analytic equivariance and zero-residual cases; results in `tests/`.")
    A("")
    A("### 5.7 Limitations and responsible interpretation")
    A("")
    A("1. **Consistency is not accuracy.** A tracker can be systematically biased or output a constant pitch and be "
      "perfectly self-consistent. PCB deliberately does not use labels; clean voiced coverage, non-degenerate "
      "activity and the companion accuracy benchmark are needed to interpret consistency.")
    A("2. **Interference axis is stability, not ground truth.** The clean reference is the tracker's own output; "
      "changes under interference may reflect either genuine failure to track the target or sensitivity to "
      "unmasked information. Low TBR (≤0 dB) makes the target non-dominant or inaudible; curves should be read "
      "by level, not only as a single averaged index.")
    A("3. **Resampling is not realistic natural pitch change.** It couples F0, tempo, formants and vibrato rate and "
      "is deliberately a simple analytic covariate shift; direct resampling avoids WSOLA/phase-vocoder F0 "
      "artefacts but is not an ecologically natural singing corpus. Reversed speech is likewise a stress test.")
    A("4. **Fixed operating points.** Results describe the published provider/official defaults with the common "
      "32.7–1200 Hz domain and 16 kHz grid. Re-tuning thresholds, changing pitch range, or using GPU/streaming "
      "variants can change consistency; this benchmark does not measure those degrees of freedom.")
    A("5. **Intrinsic degeneracy guard.** All-unvoiced trackers have an empty primary denominator and are reported "
      "as undefined/degenerate (not ranked). Constant-pitch trackers can pass reversal but fail rate scaling. "
      "PCB does not claim to detect every stable bias; always inspect clean activity coverage.")
    A("6. **CIs refer to the fixed ten corpora and their clips.** The cluster bootstrap accounts for within-clip "
      "correlation of the 29 probes but does not model speaker-population uncertainty or corpus-selection uncertainty.")
    A("")
    A("## 6. Reproducibility")
    A("")
    A("```powershell")
    A("$root = '...\\pitch_consistency_benchmark'")
    A("$env:PYTHONPATH = $root")
    A("python -m pcb manifest --root $root")
    A("python -m pcb run --root $root --workers 6")
    A("python -m pcb score --root $root")
    A("python -m pcb report --root $root")
    A("python -m pytest -q tests")
    A("```")
    A("")
    A("**Artifacts**: `results/cells/<tracker>/<condition>.json` (per-clip counts and diagnostics), "
      "`results/baselines/` (frozen clean outputs), `results/summary.json`, `results/tables/*.csv`, "
      "`reports/figures/*.png|svg`, `data/source_manifest.json` (including its embedded `design` block).")
    A("")
    A("**Citation / attribution**: If you use this benchmark, cite the source corpus lars76/pitch-benchmark "
      "v2.1 and the trackers' original publications. The PCB code is released under the MIT License; the "
      "original audio dataset retains its own license and is not redistributed here.")
    A("")
    A("---")
    A("")
    A("## Appendix A. Full per-condition table (all 29 probes, E2E@50 %)")
    A("")
    header = ["Condition"] + [display(t) for t in order]
    rows = []
    for c in summary["conditions"]:
        vals = [cond[t][c["id"]]["e2e_50_pct"] for t in order]
        best = winner_mark(vals, True)
        rows.append([c["label"]] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)])
    A(md_table(rows, header, ["---"] + ["---:"] * len(order)))
    A("")
    A("## Appendix B. Full per-condition conditional pitch agreement @50c (%)")
    A("")
    rows = []
    for c in summary["conditions"]:
        vals = [cond[t][c["id"]]["conditional_50_pct"] for t in order]
        best = winner_mark(vals, True)
        rows.append([c["label"]] + [(f"**{v:.2f}**" if b else f"{v:.2f}") for v, b in zip(vals, best)])
    A(md_table(rows, header, ["---"] + ["---:"] * len(order)))
    A("")
    A("## Appendix C. Full per-condition voiced retention (%)")
    A("")
    rows = []
    for c in summary["conditions"]:
        vals = [cond[t][c["id"]]["voiced_retention_pct"] for t in order]
        best = winner_mark(vals, True)
        rows.append([c["label"]] + [(f"**{v:.1f}**" if b else f"{v:.1f}") for v, b in zip(vals, best)])
    A(md_table(rows, header, ["---"] + ["---:"] * len(order)))
    A("")
    return "\n".join(lines) + "\n"


HTML_CSS = """
:root { --fg:#1b1f24; --muted:#57606a; --bg:#ffffff; --accent:#0b5cad; --border:#d0d7de; --soft:#f6f8fa; }
* { box-sizing: border-box; }
body { margin:0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
       color:var(--fg); background:var(--bg); line-height:1.62; }
.wrap { max-width: 1180px; margin: 0 auto; padding: 2.2rem 1.6rem 4rem; }
h1 { font-size: 2rem; letter-spacing:-.02em; margin-bottom:.2rem; }
h2 { font-size:1.45rem; margin-top:2.4rem; padding-bottom:.35rem; border-bottom:1px solid var(--border); }
h3 { font-size:1.13rem; margin-top:1.7rem; }
p, li { font-size:.96rem; }
blockquote { border-left:4px solid var(--accent); background:var(--soft); margin:1.1rem 0; padding:.7rem 1rem; color:#24313f; }
table { border-collapse: collapse; width:100%; margin: .8rem 0 1.2rem; font-size:.86rem; display:block; overflow-x:auto; }
th, td { padding:.36rem .52rem; border-bottom:1px solid #e5e9ed; text-align:right; white-space:nowrap; }
th:first-child, td:first-child { text-align:left; }
th { background:var(--soft); position:sticky; top:0; font-weight:650; }
tr:nth-child(even) td { background:#fbfcfd; }
code { background:var(--soft); padding:.08rem .3rem; border-radius:4px; font-size:.86em; }
pre { background:#0d1117; color:#e6edf3; padding:1rem; border-radius:8px; overflow-x:auto; font-size:.84rem; }
pre code { background:transparent; padding:0; }
img { max-width:100%; height:auto; display:block; margin:1rem auto .3rem; border:1px solid var(--border); border-radius:6px; }
a { color:var(--accent); text-decoration:none; } a:hover { text-decoration:underline; }
.meta { color:var(--muted); font-size:.88rem; margin-bottom:1rem; }
@media print { .wrap { max-width: none; } table { display:table; font-size:.72rem; } img { page-break-inside:avoid; } }
"""


def build_report(root: Path | None = None, results_dir: Path | None = None,
                 reports_dir: Path | None = None) -> dict[str, str]:
    root = Path(root) if root else default_project_root()
    results_dir = Path(results_dir) if results_dir else root / "results"
    reports_dir = Path(reports_dir) if reports_dir else root / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    summary = json.loads((results_dir / "summary.json").read_text(encoding="utf-8"))
    fig_dir = reports_dir / "figures"
    make_figures(summary, results_dir / "tables", fig_dir)
    md = _build_markdown(summary, {}, results_dir)
    (reports_dir / "REPORT.md").write_text(md, encoding="utf-8")
    # HTML with embedded CSS relative image links
    try:
        import markdown as mdlib
        body = mdlib.markdown(md, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    except Exception:
        import html
        body = "<pre>" + html.escape(md) + "</pre>"
    title = f"Pitch Consistency Benchmark v{__version__} — Report"
    html_doc = ("<!doctype html>\n<html lang='en'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width, initial-scale=1'>"
                f"<title>{title}</title><style>{HTML_CSS}</style></head><body><div class='wrap'>"
                f"{body}</div></body></html>\n")
    (reports_dir / "report.html").write_text(html_doc, encoding="utf-8")
    print(f"[report] wrote {reports_dir / 'REPORT.md'} and report.html")
    return {"markdown": str(reports_dir / "REPORT.md"), "html": str(reports_dir / "report.html")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(default_project_root()))
    ap.add_argument("--results", default=None)
    ap.add_argument("--reports", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root)
    build_report(root, Path(args.results) if args.results else None,
                 Path(args.reports) if args.reports else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
