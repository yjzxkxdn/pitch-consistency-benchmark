"""Scoring, paired cluster bootstrap and serialisation for PCB v1.0."""
from __future__ import annotations

import csv
import json
import math
import platform
import sys
import zlib
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from . import __version__, config
from .adapters import TRACKER_METADATA, tracker_info_document
from .manifest import load_manifest, records
from .metrics import derive_rates
from .runner import _json_safe, atomic_write_json, cell_path


RATE_FIELDS = (
    "e2e_50_pct", "conditional_50_pct", "voiced_retention_pct",
    "voiced_dropout_pct", "conditional_10_pct", "conditional_25_pct",
    "conditional_100_pct", "conditional_200_pct", "octave_up_pct",
    "octave_down_pct", "unvoiced_retention_pct", "false_activation_pct",
    "voicing_agreement_pct", "median_abs_cents", "p90_abs_cents",
    "p95_abs_cents", "mean_abs_cents", "mean_signed_cents",
    "n_range_excluded_pct_of_voiced",
)
COUNT_FIELDS = (
    "n_frames", "n_base_voiced_raw", "n_range_excluded", "n_ref", "n_unvoiced",
    "n_scored", "n_both", "n_dropout", "n_false_activation", "n_unvoiced_kept",
    "n_octave_up", "n_octave_down",
)


def _sum_stats(stats_list: list[dict]) -> dict:
    out: dict[str, Any] = {}
    for k in COUNT_FIELDS + tuple(f"n_within_{c}" for c in config.WITHIN_CENTS) \
            + ("sum_abs_cents", "sum_signed_cents"):
        out[k] = sum(float(s.get(k, 0) or 0) for s in stats_list)
        if k.startswith("n_"):
            out[k] = int(round(out[k]))
    return out


def summarize_stats_list(stats_list: list[dict]) -> dict:
    """Pooled count rates for one group plus clip-macro residual quantiles."""
    if not stats_list:
        return {"n_clips": 0}
    total = _sum_stats(stats_list)
    rates = derive_rates(total)
    # Quantiles cannot be pooled from counts; report the clip-macro mean of
    # per-clip quantiles (each source clip contributes equally).
    for key in ("median_abs_cents", "p90_abs_cents", "p95_abs_cents"):
        vals = [float(s[key]) for s in stats_list if s.get(key) is not None]
        rates[key] = float(np.mean(vals)) if vals else None
    rates.update({k: total[k] for k in COUNT_FIELDS})
    rates["n_clips"] = len(stats_list)
    return rates


def _macro_stats(summaries: list[dict]) -> dict:
    """Equal-weight macro over corpora (or another fixed list of groups)."""
    summaries = [s for s in summaries if s.get("n_clips", 0) > 0]
    if not summaries:
        return {"n_clips": 0}
    out: dict[str, Any] = {"n_clips": sum(int(s.get("n_clips", 0)) for s in summaries)}
    for k in RATE_FIELDS:
        vals = [float(s[k]) for s in summaries if s.get(k) is not None]
        out[k] = float(np.mean(vals)) if vals else None
    for k in COUNT_FIELDS:
        out[k] = int(sum(int(s.get(k, 0)) for s in summaries))
    return out


def _load_cells(results_dir: Path, tracker: str, manifest_doc: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for cid in config.ALL_CELL_IDS:
        p = cell_path(results_dir, tracker, cid)
        if not p.exists():
            raise FileNotFoundError(f"missing cell: {tracker}/{cid}")
        doc = json.loads(p.read_text(encoding="utf-8"))
        if doc.get("status") != "ok":
            raise ValueError(f"cell not complete: {tracker}/{cid} status={doc.get('status')}")
        if doc.get("manifest_digest") != manifest_doc["manifest_digest"]:
            raise ValueError(f"manifest digest mismatch in {tracker}/{cid}")
        if len(doc["clips"]) != len(manifest_doc["clips"]):
            raise ValueError(f"clip count mismatch in {tracker}/{cid}")
        out[cid] = doc
    return out


def _corpus_maps(manifest_doc: dict) -> tuple[list[str], dict[str, list[int]]]:
    corpora = sorted(manifest_doc["corpora"])
    by_corpus: dict[str, list[int]] = {c: [] for c in corpora}
    for rec in sorted(manifest_doc["clips"], key=lambda r: r["index"]):
        by_corpus[rec["corpus"]].append(rec["index"])
    return corpora, by_corpus


def _summary_for_cell(cell_doc: dict, corpora: list[str], clips_by_corpus: dict[str, list[int]],
                      clip_index: dict[int, int]) -> tuple[dict, dict]:
    """Return (macro condition summary, per-corpus summaries)."""
    recs = {r["index"]: r for r in cell_doc["clips"]}
    per_corpus: dict[str, dict] = {}
    for c in corpora:
        stats_list = [recs[i]["stats"] for i in clips_by_corpus[c]]
        per_corpus[c] = summarize_stats_list(stats_list)
    overall = _macro_stats([per_corpus[c] for c in corpora])
    return overall, per_corpus


def _bootstrap_counts(corpora: list[str], clips_by_corpus: dict[str, list[int]],
                      n_boot: int, seed: int) -> dict[str, np.ndarray]:
    """Common random numbers: one clip-resample matrix per corpus."""
    out: dict[str, np.ndarray] = {}
    for c in corpora:
        k = len(clips_by_corpus[c])
        rng = np.random.default_rng(np.random.SeedSequence(
            [int(seed), 7301, int(zlib.crc32(c.encode("utf-8")))]))
        picks = rng.integers(0, k, size=(n_boot, k), dtype=np.int32)
        out[c] = picks.astype(np.int64)
    return out


def _counts_matrix(picks: np.ndarray) -> np.ndarray:
    n_boot, k = picks.shape
    flat = picks + (np.arange(n_boot, dtype=np.int64) * k)[:, None]
    return np.bincount(flat.ravel(), minlength=n_boot * k).reshape(n_boot, k).astype(np.float64)


def _dominance(order: list[str], point: dict[str, float], reps: dict[str, np.ndarray],
               alpha: float = config.ALPHA) -> dict:
    pairs = [(a, b) for i, a in enumerate(order) for b in order[i + 1:]]
    if not pairs:
        return {"crit": None, "n_pairs": 0, "pairs": {},
                "totals": {a: {"beats": 0, "loses_to": 0, "undetermined": 0} for a in order}}
    d_hat, se, tstats = {}, {}, []
    for a, b in pairs:
        d = reps[a] - reps[b]
        s = float(np.std(d, ddof=1))
        d_hat[(a, b)] = float(point[a] - point[b])
        se[(a, b)] = s
        tstats.append((d - np.mean(d)) / (s + 1e-12))
    crit = float(np.percentile(np.max(np.abs(np.stack(tstats)), axis=0),
                               100.0 * (1.0 - alpha)))
    out_pairs: dict[str, dict] = {}
    totals = {a: {"beats": 0, "loses_to": 0, "undetermined": 0} for a in order}
    for (a, b), d in d_hat.items():
        s = se[(a, b)]
        sig = bool(s > 1e-12 and not (d - crit * s <= 0.0 <= d + crit * s))
        out_pairs[f"{a}|{b}"] = {
            "diff_pp": d, "se_pp": s, "halfwidth_pp": crit * s,
            "simultaneous_low_pp": d - crit * s,
            "simultaneous_high_pp": d + crit * s,
            "significant": sig,
            "first_better": bool(sig and d > 0),
            "second_better": bool(sig and d < 0),
        }
        if sig and d > 0:
            totals[a]["beats"] += 1
            totals[b]["loses_to"] += 1
        elif sig and d < 0:
            totals[b]["beats"] += 1
            totals[a]["loses_to"] += 1
        else:
            totals[a]["undetermined"] += 1
            totals[b]["undetermined"] += 1
    return {"crit": crit, "n_pairs": len(pairs), "pairs": out_pairs, "totals": totals}


def _write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})


def run_scoring(manifest_path: Path, results_dir: Path, out_path: Path,
                n_boot: int = config.N_BOOT, seed: int = config.BOOT_SEED) -> dict:
    manifest_doc = load_manifest(manifest_path)
    manifest_clips = records(manifest_doc)
    corpora, clips_by_corpus = _corpus_maps(manifest_doc)
    clip_index = {rec.index: i for i, rec in enumerate(manifest_clips)}

    cell_dirs = sorted([p.name for p in (results_dir / "cells").iterdir() if p.is_dir()])
    trackers = [t for t in cell_dirs if t in TRACKER_METADATA
                and all(cell_path(results_dir, t, cid).exists() for cid in config.ALL_CELL_IDS)]
    if not trackers:
        raise RuntimeError(f"no complete trackers found in {results_dir / 'cells'}")
    # Keep a stable human order: design metadata order.
    trackers = [t for t in TRACKER_METADATA if t in trackers]
    cells = {t: _load_cells(results_dir, t, manifest_doc) for t in trackers}

    conditions_point: dict[str, dict[str, dict]] = {t: {} for t in trackers}
    corpus_point: dict[str, dict[str, dict]] = {t: {} for t in trackers}
    clean_summary: dict[str, dict] = {}
    qc: dict[str, Any] = {"trackers": {}}
    for t in trackers:
        clean_overall, clean_pc = _summary_for_cell(
            cells[t][config.CONTROL_ID], corpora, clips_by_corpus, clip_index)
        recs_clean = cells[t][config.CONTROL_ID]["clips"]
        # Clean activity coverage: fraction of valid clean frames judged voiced.
        n_ref_sum = sum(int(r["stats"]["n_ref"]) for r in recs_clean)
        n_scored_sum = sum(int(r["stats"]["n_scored"]) for r in recs_clean)
        n_nonempty = sum(1 for r in recs_clean if int(r["stats"]["n_ref"]) > 0)
        clean_summary[t] = {
            "overall": clean_overall,
            "per_corpus": clean_pc,
            "clean_voiced_coverage_pct": 100.0 * n_ref_sum / n_scored_sum if n_scored_sum else 0.0,
            "clean_voiced_clips_pct": 100.0 * n_nonempty / len(recs_clean) if recs_clean else 0.0,
            "clean_ref_frames": n_ref_sum,
            "clean_scored_frames": n_scored_sum,
        }
        corpus_point[t] = {c: {} for c in corpora}
        errors = 0
        for cid in (config.CONTROL_ID,) + tuple(c.id for c in config.CONDITIONS):
            overall, per_corpus = _summary_for_cell(
                cells[t][cid], corpora, clips_by_corpus, clip_index)
            if cid == config.CONTROL_ID:
                clean_summary[t]["control_stats"] = overall
                continue
            conditions_point[t][cid] = overall
            for c in corpora:
                corpus_point[t][c][cid] = per_corpus[c]
        for cid, doc in cells[t].items():
            errors += int(doc.get("error_count", 0))
        qc["trackers"][t] = {"cells": len(cells[t]), "clip_errors": errors,
                             "complete": errors == 0}
        qc["trackers"][t]["total_inference_seconds_logged"] = float(sum(
            d.get("elapsed_s", 0.0) for d in cells[t].values()))

    # ------------------------------------------------------------------
    # Paired cluster bootstrap over source clips (within corpus).
    # ------------------------------------------------------------------
    picks_by_corpus = _bootstrap_counts(corpora, clips_by_corpus, int(n_boot), int(seed)) \
        if n_boot and n_boot > 0 else {}
    counts_matrices = {c: _counts_matrix(p) for c, p in picks_by_corpus.items()}
    cond_reps: dict[str, dict[str, np.ndarray]] = {t: {} for t in trackers}
    if n_boot and n_boot > 0:
        for t in trackers:
            for cid in (c.id for c in config.CONDITIONS):
                recs = {r["index"]: r for r in cells[t][cid]["clips"]}
                rep_sum = np.zeros(int(n_boot), dtype=np.float64)
                for c in corpora:
                    idxs = clips_by_corpus[c]
                    n_ref = np.array([recs[i]["stats"]["n_ref"] for i in idxs], dtype=np.float64)
                    n_win = np.array([recs[i]["stats"]["n_within_50"] for i in idxs], dtype=np.float64)
                    mat = counts_matrices[c]
                    ref_b = mat @ n_ref
                    win_b = mat @ n_win
                    corp = np.divide(win_b * 100.0, ref_b, out=np.zeros_like(ref_b),
                                     where=ref_b > 0)
                    rep_sum += corp / len(corpora)
                cond_reps[t][cid] = rep_sum

    suite_names = ("pcb", "gei", "isi", "rate", "reverse", "reverse_rate",
                   "noise", "speech", "music")
    suite_point: dict[str, dict[str, float]] = {t: {} for t in trackers}
    suite_reps: dict[str, dict[str, np.ndarray]] = {t: {} for t in trackers}
    suite_indices: dict[str, dict[str, dict]] = {t: {} for t in trackers}
    for t in trackers:
        for suite in suite_names:
            if suite == "pcb":
                val = 0.5 * (sum(conditions_point[t][c]["e2e_50_pct"] for c in config.GEOMETRY_IDS) /
                             len(config.GEOMETRY_IDS) +
                             sum(conditions_point[t][c]["e2e_50_pct"] for c in config.INTERFERENCE_IDS) /
                             len(config.INTERFERENCE_IDS))
                suite_point[t]["pcb"] = float(val)
            else:
                ids = config.SUITES[suite]
                vals = [conditions_point[t][c]["e2e_50_pct"] for c in ids
                        if conditions_point[t][c]["e2e_50_pct"] is not None]
                suite_point[t][suite] = float(np.mean(vals)) if vals else float("nan")
            if n_boot and n_boot > 0:
                if suite == "pcb":
                    rep = 0.5 * (np.mean([cond_reps[t][c] for c in config.GEOMETRY_IDS], axis=0) +
                                 np.mean([cond_reps[t][c] for c in config.INTERFERENCE_IDS], axis=0))
                else:
                    rep = np.mean([cond_reps[t][c] for c in config.SUITES[suite]], axis=0)
                suite_reps[t][suite] = rep
                lo, hi = np.percentile(rep, [2.5, 97.5])
                ci = [float(lo), float(hi)]
            else:
                ci = None
            suite_indices[t][suite] = {"value_pct": float(suite_point[t][suite]), "ci95_pct": ci}

    order = sorted(trackers, key=lambda t: -suite_point[t]["pcb"])
    dominance: dict[str, Any] = {}
    if n_boot and n_boot > 0:
        for suite in suite_names:
            dominance[suite] = _dominance(
                order, {t: suite_point[t][suite] for t in trackers},
                {t: suite_reps[t][suite] for t in trackers})

    # ------------------------------------------------------------------
    # Assemble summary and CSV tables.
    # ------------------------------------------------------------------
    summary = {
        "schema": "pcb-summary-v1",
        "benchmark_version": __version__,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_digest": manifest_doc["manifest_digest"],
        "source_summary": {
            "clips": manifest_doc["clip_count"],
            "corpora": len(corpora),
            "audio_seconds": manifest_doc["audio_seconds"],
            "test_clips": {c: manifest_doc["corpora"][c]["clips"] for c in corpora},
        },
        "environment": {
            "python": sys.version.split()[0], "platform": platform.platform(),
            "numpy": np.__version__,
        },
        "trackers": {t: tracker_info_document()[t] for t in trackers},
        "conditions": [config.CONDITION_BY_ID[cid].__dict__ for cid in
                       (c.id for c in config.CONDITIONS)],
        "suites": {k: list(v) for k, v in config.SUITES.items()},
        "clean_control": clean_summary,
        "conditions_by_tracker": conditions_point,
        "corpus_by_tracker": corpus_point,
        "suite_indices": suite_indices,
        "order": order,
        "dominance": dominance,
        "bootstrap": {"n_boot": int(n_boot), "seed": int(seed),
                      "unit": "source clip, resampled with replacement within corpus",
                      "common_random_numbers": True},
        "quality_control": qc,
        "definitions": {
            "pcb": "Balanced co-headline: 0.5 * GEI + 0.5 * ISI",
            "gei": "Geometric Equivariance Index: mean E2E@50 over 9 geometric conditions",
            "isi": "Interference Stability Index: mean E2E@50 over 4 interference types x 5 TBR levels",
            "e2e_50_pct": "100 * frames {baseline voiced in domain AND transformed voiced AND |residual|<50 cents} / baseline voiced in-domain frames",
            "conditional_50_pct": "within 50 cents among frames voiced in both runs",
            "voiced_retention_pct": "100 * frames voiced in both / baseline voiced in-domain frames",
            "clean_voiced_coverage_pct": "clean control: fraction of valid clean frames judged voiced; activity QC, not accuracy",
        },
    }
    out_path = Path(out_path)
    atomic_write_json(out_path, summary)
    tables = results_dir / "tables"
    tables.mkdir(parents=True, exist_ok=True)

    # leaderboard.csv
    rows = []
    for t in order:
        st = suite_indices[t]
        meta = TRACKER_METADATA[t]
        row = {"tracker": t, "display": meta.display, "family": meta.family,
               "clean_voiced_coverage_pct": clean_summary[t]["clean_voiced_coverage_pct"],
               "clean_voiced_clips_pct": clean_summary[t]["clean_voiced_clips_pct"]}
        for s in suite_names:
            row[f"{s}_pct"] = st[s]["value_pct"]
            ci = st[s]["ci95_pct"]
            row[f"{s}_ci_lo"] = ci[0] if ci else None
            row[f"{s}_ci_hi"] = ci[1] if ci else None
        rows.append(row)
    fields = ["tracker", "display", "family", "clean_voiced_coverage_pct",
              "clean_voiced_clips_pct"]
    for s in suite_names:
        fields += [f"{s}_pct", f"{s}_ci_lo", f"{s}_ci_hi"]
    _write_csv(tables / "leaderboard.csv", rows, fields)

    # by_condition.csv
    rows = []
    for t in order:
        for c in config.CONDITIONS:
            base = conditions_point[t][c.id]
            row = {"tracker": t, "display": TRACKER_METADATA[t].display,
                   "condition": c.id, "label": c.label, "suite": c.suite, "kind": c.kind,
                   "interference_type": c.interference_type, "semitones": c.semitones,
                   "reverse": c.reverse, "tbr_db": c.tbr_db}
            row.update({k: base.get(k) for k in RATE_FIELDS + COUNT_FIELDS + ("n_clips",)})
            rows.append(row)
    cond_fields = ["tracker", "display", "condition", "label", "suite", "kind",
                   "interference_type", "semitones", "reverse", "tbr_db"] + \
                  list(RATE_FIELDS) + list(COUNT_FIELDS) + ["n_clips"]
    _write_csv(tables / "by_condition.csv", rows, cond_fields)

    # by_corpus.csv
    rows = []
    for t in order:
        for c in corpora:
            cp = clean_summary[t]["per_corpus"][c]
            cov = (100.0 * cp["n_ref"] / cp["n_scored"]) if cp.get("n_scored") else None
            row = {"tracker": t, "display": TRACKER_METADATA[t].display, "corpus": c,
                   "condition": "clean", "e2e_50_pct": clean_summary[t]["per_corpus"][c]["e2e_50_pct"],
                   "clean_voiced_coverage_pct": cov}
            for suite in ("gei", "isi", "rate", "reverse", "reverse_rate", "noise", "speech", "music"):
                ids = config.SUITES[suite]
                vals = [corpus_point[t][c][cid]["e2e_50_pct"] for cid in ids
                        if corpus_point[t][c][cid]["e2e_50_pct"] is not None]
                row[f"{suite}_pct"] = float(np.mean(vals)) if vals else None
            row["pcb_pct"] = 0.5 * (row["gei_pct"] + row["isi_pct"])
            rows.append(row)
    corpus_fields = ["tracker", "display", "corpus", "pcb_pct", "gei_pct", "isi_pct",
                     "rate_pct", "reverse_pct", "reverse_rate_pct", "noise_pct",
                     "speech_pct", "music_pct", "clean_voiced_coverage_pct"]
    # Also write a long format corpus x condition table for completeness.
    _write_csv(tables / "by_corpus.csv", rows, corpus_fields)
    long_rows = []
    for t in order:
        for c in corpora:
            for cid in (x.id for x in config.CONDITIONS):
                base = corpus_point[t][c][cid]
                row = {"tracker": t, "corpus": c, "condition": cid}
                row.update({k: base.get(k) for k in RATE_FIELDS + COUNT_FIELDS + ("n_clips",)})
                long_rows.append(row)
    _write_csv(tables / "by_corpus_condition.csv", long_rows,
               ["tracker", "corpus", "condition"] + list(RATE_FIELDS) + list(COUNT_FIELDS) + ["n_clips"])

    # pairwise.csv (for every reported suite)
    rows = []
    for suite in suite_names:
        dom = dominance.get(suite)
        if not dom:
            continue
        for pair, v in dom["pairs"].items():
            rows.append({"suite": suite, "pair": pair, **v})
    if rows:
        _write_csv(tables / "pairwise.csv", rows,
                   ["suite", "pair", "diff_pp", "se_pp", "halfwidth_pp",
                    "simultaneous_low_pp", "simultaneous_high_pp",
                    "significant", "first_better", "second_better"])
    print(f"[score] wrote {out_path} and CSV tables; order={order}")
    for t in order:
        st = suite_indices[t]
        print(f"  {t:8s} PCB={st['pcb']['value_pct']:.2f} "
              f"GEI={st['gei']['value_pct']:.2f} ISI={st['isi']['value_pct']:.2f} "
              f"clean_coverage={clean_summary[t]['clean_voiced_coverage_pct']:.1f}%")
    return summary
