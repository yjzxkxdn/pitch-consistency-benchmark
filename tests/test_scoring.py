"""End-to-end scoring test on a tiny synthetic result tree (no audio/model)."""
import json
from pathlib import Path

import numpy as np
import pytest

from pcb import config
from pcb import scoring
from pcb.runner import atomic_write_json


def _fake_stats(n_ref=100, n_both=None, n_win=80, n_frames=200):
    if n_both is None:
        n_both = n_ref - 2
    n_unvoiced = max(0, n_frames - n_ref)
    n_false = 0
    out = {
        "n_frames": n_frames, "n_base_voiced_raw": n_ref, "n_range_excluded": 0,
        "n_ref": n_ref, "n_unvoiced": n_unvoiced, "n_scored": n_ref + n_unvoiced,
        "n_both": n_both, "n_dropout": n_ref - n_both,
        "n_false_activation": n_false, "n_unvoiced_kept": n_unvoiced,
        "n_octave_up": 0, "n_octave_down": 0, "sum_abs_cents": 1.0,
        "sum_signed_cents": 0.0, "median_abs_cents": 0.5,
        "p90_abs_cents": 1.5, "p95_abs_cents": 2.0, "mean_abs_cents": 0.5,
        "mean_signed_cents": 0.0,
    }
    for c in config.WITHIN_CENTS:
        out[f"n_within_{c}"] = n_win if c >= 50 else max(0, n_win - 5)
    return out


def _make_results(tmp_path: Path, trackers=("praat", "shs", "swipe")):
    results = tmp_path / "results"
    manifest = {
        "manifest_digest": "test-digest",
        "clips": [{"index": i, "corpus": c, "clip": f"{i:03d}", "key": f"{c}/{i:03d}",
                   "frames": 16000 * 2, "sample_rate": 16000, "duration_s": 2.0,
                   "relpath": "x", "sha256": "x"}
                  for i, c in enumerate(["A", "A", "A", "A", "B", "B", "B", "B"])],
        "corpora": {"A": {"clips": 4}, "B": {"clips": 4}},
        "clip_count": 8, "audio_seconds": 16.0,
    }
    mpath = tmp_path / "manifest.json"
    atomic_write_json(mpath, manifest)
    for ti, t in enumerate(trackers):
        for cid in config.ALL_CELL_IDS:
            clips = []
            for r in manifest["clips"]:
                if cid == config.CONTROL_ID:
                    st = _fake_stats(n_ref=100, n_both=100, n_win=100, n_frames=100)
                else:
                    # tracker-specific deterministic stats
                    base = 80 - ti * 5
                    if cid.startswith("music_m") or cid == "music_m5":
                        base -= 10
                    n_ref = 100
                    n_both = 96
                    n_win = max(0, min(n_both, base + (r["index"] % 3)))
                    st = _fake_stats(n_ref=n_ref, n_both=n_both, n_win=n_win)
                clips.append({"index": r["index"], "corpus": r["corpus"], "clip": r["clip"],
                              "key": r["key"], "error": None, "stats": st})
            doc = {"schema": "pcb-cell-v1", "benchmark_version": config.VERSION,
                   "manifest_digest": "test-digest", "tracker": t,
                   "condition": {"id": cid}, "status": "ok", "error_count": 0,
                   "clip_count": len(clips), "elapsed_s": 0.0, "clips": clips}
            atomic_write_json(results / "cells" / t / f"{cid}.json", doc)
    return results, mpath


def test_scoring_pipeline_end_to_end(tmp_path):
    results, mpath = _make_results(tmp_path)
    out = results / "summary.json"
    summary = scoring.run_scoring(mpath, results, out, n_boot=200, seed=1)
    assert out.exists()
    assert summary["order"] == ["praat", "shs", "swipe"]
    # All conditions present, clean control perfect
    for t in summary["order"]:
        assert summary["clean_control"][t]["clean_voiced_coverage_pct"] == 100.0
        assert set(summary["conditions_by_tracker"][t]) == {c.id for c in config.CONDITIONS}
        for suite in ("pcb", "gei", "isi", "rate", "reverse", "noise", "speech", "music"):
            idx = summary["suite_indices"][t][suite]
            assert 0.0 <= idx["value_pct"] <= 100.0
            assert idx["ci95_pct"][0] <= idx["ci95_pct"][1]
    # pcb = balanced GEI/ISI
    for t in summary["order"]:
        pcb = summary["suite_indices"][t]["pcb"]["value_pct"]
        gei = summary["suite_indices"][t]["gei"]["value_pct"]
        isi = summary["suite_indices"][t]["isi"]["value_pct"]
        assert pcb == pytest.approx(0.5 * (gei + isi))
    # CSV files exist and are nonempty
    for name in ("leaderboard.csv", "by_condition.csv", "by_corpus.csv", "pairwise.csv"):
        p = results / "tables" / name
        assert p.exists() and p.stat().st_size > 50
    # Paired bootstrap: GEI identical for all trackers on... not here; just ensure dominance has pairs
    dom = summary["dominance"]["pcb"]
    assert dom["n_pairs"] == 3
    assert set(dom["totals"]) == {"praat", "shs", "swipe"}
    # bootstrap reps can be reproduced exactly with same inputs/seed
    summary2 = scoring.run_scoring(mpath, results, results / "summary2.json", n_boot=200, seed=1)
    for t in summary["order"]:
        for suite in ("pcb", "gei", "isi"):
            assert summary["suite_indices"][t][suite]["ci95_pct"] == \
                pytest.approx(summary2["suite_indices"][t][suite]["ci95_pct"])


def test_report_builder_renders_tables_and_figures(tmp_path):
    results, mpath = _make_results(tmp_path)
    scoring.run_scoring(mpath, results, results / "summary.json", n_boot=100, seed=1)
    from pcb.report import build_report
    root = tmp_path / "proj"
    (root / "data").mkdir(parents=True)
    manifest_copy = json.loads(mpath.read_text(encoding="utf-8"))
    manifest_copy["corpora"] = {"A": {"clips": 4, "audio_seconds": 8.0},
                                "B": {"clips": 4, "audio_seconds": 8.0}}
    # report resolves the project root's manifest; tests monkeypatch default_project_root below
    (root / "data" / "source_manifest.json").write_text(json.dumps(manifest_copy), encoding="utf-8")
    import pcb.report as report_mod
    old = report_mod.default_project_root
    report_mod.default_project_root = lambda: root
    reports = tmp_path / "reports"
    try:
        build_report(root, results, reports)
    finally:
        report_mod.default_project_root = old
    md = (reports / "REPORT.md").read_text(encoding="utf-8")
    assert "Results at a glance" in md
    assert "Praat" in md and "SWIPE" in md
    assert "TN" not in md
    assert (reports / "report.html").stat().st_size > 1000
    for fig in ("fig1_geometric_equivariance.png", "fig2_interference_curves.png",
                "fig3_suite_scores.png"):
        assert (reports / "figures" / fig).stat().st_size > 5000
