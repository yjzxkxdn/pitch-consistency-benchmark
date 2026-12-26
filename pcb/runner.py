"""Resumable parallel runner for baselines and probe cells."""
from __future__ import annotations

import json
import os
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from . import config
from .adapters import create_tracker, project_root
from .manifest import load_audio, load_manifest, records, sha256_file
from .metrics import PitchTrack, evaluate_pair
from .transforms import DonorBank, add_interference, geometry_audio


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        return v if np.isfinite(v) else None
    if isinstance(obj, Path):
        return str(obj)
    return obj


def atomic_write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(_json_safe(obj), ensure_ascii=False, indent=2,
                              allow_nan=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def baseline_paths(results_dir: Path, tracker: str) -> tuple[Path, Path]:
    d = Path(results_dir) / "baselines"
    return d / f"{tracker}.npz", d / f"{tracker}.json"


def cell_path(results_dir: Path, tracker: str, condition_id: str) -> Path:
    return Path(results_dir) / "cells" / tracker / f"{condition_id}.json"


def load_baseline(results_dir: Path, tracker: str) -> dict[int, PitchTrack]:
    npz_path, _ = baseline_paths(results_dir, tracker)
    out: dict[int, PitchTrack] = {}
    with np.load(npz_path, allow_pickle=False) as z:
        for key in z.files:
            if key.startswith("p"):
                idx = int(key[1:])
                pitch = np.asarray(z[key], dtype=np.float64)
                voiced = np.asarray(z[f"v{idx:04d}"], dtype=bool)
                out[idx] = PitchTrack(pitch=pitch, voiced=voiced)
    return out


def _cell_document(tracker: str, condition_id: str, records_out: list[dict],
                   manifest_doc: dict, elapsed_s: float, errors: int,
                   extra: dict | None = None) -> dict:
    cond = {"id": config.CONTROL_ID, "kind": "control", "label": "clean control (identity)"} \
        if condition_id == config.CONTROL_ID else {
            "id": config.CONDITION_BY_ID[condition_id].id,
            "kind": config.CONDITION_BY_ID[condition_id].kind,
            "label": config.CONDITION_BY_ID[condition_id].label,
            "semitones": config.CONDITION_BY_ID[condition_id].semitones,
            "reverse": config.CONDITION_BY_ID[condition_id].reverse,
            "interference_type": config.CONDITION_BY_ID[condition_id].interference_type,
            "tbr_db": config.CONDITION_BY_ID[condition_id].tbr_db,
            "suite": config.CONDITION_BY_ID[condition_id].suite,
        }
    return {
        "schema": "pcb-cell-v1",
        "benchmark_version": config.VERSION,
        "manifest_digest": manifest_doc["manifest_digest"],
        "tracker": tracker,
        "condition": cond,
        "status": "ok" if errors == 0 and len(records_out) == len(manifest_doc["clips"])
                  else "errors",
        "error_count": int(errors),
        "clip_count": len(records_out),
        "elapsed_s": round(float(elapsed_s), 3),
        "timestamp_utc": _now(),
        "extra": extra or {},
        "clips": records_out,
    }


def run_baseline(tracker_name: str, manifest_path: Path, dataset_dir: Path,
                 results_dir: Path, force: bool = False) -> str:
    manifest_doc = load_manifest(manifest_path)
    npz_path, meta_path = baseline_paths(results_dir, tracker_name)
    if not force and npz_path.exists() and meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("manifest_digest") == manifest_doc["manifest_digest"] and meta.get("status") == "ok":
            # Rebuild the clean-control cell if it was removed.
            cp = cell_path(results_dir, tracker_name, config.CONTROL_ID)
            if not cp.exists():
                _write_clean_control(tracker_name, manifest_path, results_dir)
            return f"[baseline cached] {tracker_name}"
    t0 = time.time()
    tracker = create_tracker(tracker_name)
    recs = records(manifest_doc)
    arrays: dict[str, np.ndarray] = {}
    clean_records: list[dict] = []
    errors = 0
    for rec in recs:
        x = load_audio(dataset_dir, rec)
        tr = tracker.extract(x, config.SR)
        n_out = len(x) // config.HOP
        if len(tr.pitch) != n_out:
            raise RuntimeError(f"{tracker_name}: expected {n_out} grid frames, got {len(tr.pitch)}")
        arrays[f"p{rec.index:04d}"] = np.asarray(tr.pitch, dtype=np.float64)
        arrays[f"v{rec.index:04d}"] = np.asarray(tr.voiced, dtype=bool)
        stats = evaluate_pair(tr.pitch, tr.voiced, tr.pitch, tr.voiced, rec.frames,
                              rate=1.0, reverse=False)
        clean_records.append({
            "index": rec.index, "corpus": rec.corpus, "clip": rec.clip,
            "key": rec.key, "error": None, "stats": stats,
        })
        if (rec.index + 1) % 50 == 0:
            print(f"[baseline {tracker_name}] {rec.index + 1}/{len(recs)} clips "
                  f"{time.time() - t0:.1f}s", flush=True)
    elapsed = time.time() - t0
    npz_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_npz = npz_path.with_name(npz_path.name + f".{os.getpid()}.tmp.npz")
    np.savez_compressed(tmp_npz, **arrays)
    os.replace(tmp_npz, npz_path)
    extra = {"baseline_extract_seconds": elapsed}
    meta = {
        "schema": "pcb-baseline-v1", "benchmark_version": config.VERSION,
        "tracker": tracker_name, "manifest_digest": manifest_doc["manifest_digest"],
        "status": "ok", "clip_count": len(recs), "elapsed_s": round(elapsed, 3),
        "timestamp_utc": _now(), "npz_sha256": sha256_file(npz_path),
    }
    # Include tracker metadata without importing private state.
    from .adapters import TRACKER_METADATA
    meta["metadata"] = TRACKER_METADATA[tracker_name].__dict__
    atomic_write_json(meta_path, meta)
    cell = _cell_document(tracker_name, config.CONTROL_ID, clean_records, manifest_doc,
                          elapsed, errors, extra)
    atomic_write_json(cell_path(results_dir, tracker_name, config.CONTROL_ID), cell)
    print(f"[baseline done] {tracker_name} {len(recs)} clips in {elapsed:.1f}s", flush=True)
    return f"[baseline done] {tracker_name} {len(recs)} clips in {elapsed:.1f}s"


def _write_clean_control(tracker_name: str, manifest_path: Path, results_dir: Path) -> None:
    """Recreate clean-control cell from cached baseline arrays (no inference)."""
    manifest_doc = load_manifest(manifest_path)
    recs = records(manifest_doc)
    base = load_baseline(results_dir, tracker_name)
    out = []
    t0 = time.time()
    for rec in recs:
        tr = base[rec.index]
        stats = evaluate_pair(tr.pitch, tr.voiced, tr.pitch, tr.voiced, rec.frames)
        out.append({"index": rec.index, "corpus": rec.corpus, "clip": rec.clip,
                    "key": rec.key, "error": None, "stats": stats})
    cell = _cell_document(tracker_name, config.CONTROL_ID, out, manifest_doc,
                          time.time() - t0, 0, {"reconstructed_from_baseline": True})
    atomic_write_json(cell_path(results_dir, tracker_name, config.CONTROL_ID), cell)


def _empty_failed_stats(n_frames_guess: int = 0) -> dict:
    out = {
        "n_frames": 0, "n_base_voiced_raw": 0, "n_range_excluded": 0,
        "n_ref": 0, "n_unvoiced": 0, "n_scored": 0, "n_both": 0,
        "n_dropout": 0, "n_false_activation": 0, "n_unvoiced_kept": 0,
        "n_octave_up": 0, "n_octave_down": 0, "sum_abs_cents": 0.0,
        "sum_signed_cents": 0.0, "median_abs_cents": None, "p90_abs_cents": None,
        "p95_abs_cents": None, "mean_abs_cents": None, "mean_signed_cents": None,
    }
    for c in config.WITHIN_CENTS:
        out[f"n_within_{c}"] = 0
    return out


def run_cell(tracker_name: str, condition_id: str, manifest_path: Path,
             dataset_dir: Path, results_dir: Path, force: bool = False,
             limit_clips: int | None = None) -> str:
    manifest_doc = load_manifest(manifest_path)
    cp = cell_path(results_dir, tracker_name, condition_id)
    if not force and cp.exists():
        try:
            old = json.loads(cp.read_text(encoding="utf-8"))
            if (old.get("status") == "ok" and
                    old.get("manifest_digest") == manifest_doc["manifest_digest"] and
                    limit_clips is None):
                return f"[cell cached] {tracker_name}/{condition_id}"
        except Exception:
            pass
    if condition_id == config.CONTROL_ID:
        _write_clean_control(tracker_name, manifest_path, results_dir)
        return f"[control rebuilt] {tracker_name}"
    cond = config.CONDITION_BY_ID[condition_id]
    base = load_baseline(results_dir, tracker_name)
    tracker = create_tracker(tracker_name)
    recs = records(manifest_doc)
    if limit_clips:
        recs = recs[:int(limit_clips)]
    donor_bank = DonorBank(manifest_doc, dataset_dir, load_audio) \
        if cond.kind == "interference" else None
    t0 = time.time()
    out: list[dict] = []
    errors = 0
    extra: dict[str, Any] = {}
    if cond.kind in ("rate", "reverse", "reverse_rate"):
        from .transforms import semitone_fraction
        if cond.semitones is not None:
            frac = semitone_fraction(cond.semitones)
            extra["rate_fraction"] = f"{frac.numerator}/{frac.denominator}"
            extra["rate_exact"] = frac.numerator / frac.denominator
            extra["rate_nominal"] = 2.0 ** (cond.semitones / 12.0)
            extra["rate_cents"] = 1200.0 * np.log2(frac.numerator / frac.denominator)
    for n_done, rec in enumerate(recs):
        tclip = time.time()
        rec_doc = manifest_doc["clips"][rec.index]
        try:
            x = load_audio(dataset_dir, rec)
            if cond.kind in ("rate", "reverse", "reverse_rate"):
                if cond.kind == "reverse":
                    y, r_actual = geometry_audio(x, semitones=None, reverse=True)
                else:
                    y, r_actual = geometry_audio(x, semitones=cond.semitones,
                                                 reverse=bool(cond.reverse))
                aug = tracker.extract(y, config.SR)
                stats = evaluate_pair(base[rec.index].pitch, base[rec.index].voiced,
                                      aug.pitch, aug.voiced, rec.frames,
                                      rate=r_actual, reverse=bool(cond.reverse))
            else:
                y = add_interference(x, kind=cond.interference_type, tbr_db=float(cond.tbr_db),
                                     target=rec_doc, donor_bank=donor_bank, sr=config.SR)
                aug = tracker.extract(y, config.SR)
                stats = evaluate_pair(base[rec.index].pitch, base[rec.index].voiced,
                                      aug.pitch, aug.voiced, rec.frames, rate=1.0,
                                      reverse=False)
            err = None
        except Exception as e:
            errors += 1
            err = f"{type(e).__name__}: {e}"
            print(f"[clip error] {tracker_name}/{condition_id}/{rec.key}: {err}", flush=True)
            # Count a failed transformed extraction as total voiced loss on the
            # baseline reference frames; use analytic baseline expectation only.
            btr = base[rec.index]
            empty = PitchTrack(pitch=np.zeros_like(btr.pitch), voiced=np.zeros_like(btr.voiced))
            try:
                stats = evaluate_pair(btr.pitch, btr.voiced, empty.pitch, empty.voiced,
                                      rec.frames, rate=1.0, reverse=False)
            except Exception:
                stats = _empty_failed_stats()
        out.append({"index": rec.index, "corpus": rec.corpus, "clip": rec.clip,
                    "key": rec.key, "error": err, "stats": stats,
                    "clip_seconds": round(time.time() - tclip, 3)})
        if (n_done + 1) % 25 == 0 or n_done + 1 == len(recs):
            print(f"[cell {tracker_name}/{condition_id}] {n_done + 1}/{len(recs)} "
                  f"{time.time() - t0:.1f}s", flush=True)
    elapsed = time.time() - t0
    extra["extract_seconds"] = elapsed
    runtime = os.environ.get("PCB_RUNTIME_LABEL")
    if runtime:
        extra["runtime_label"] = runtime
    doc = _cell_document(tracker_name, condition_id, out, manifest_doc, elapsed, errors, extra)
    if limit_clips:
        doc["extra"]["limit_clips"] = int(limit_clips)
        doc["status"] = "debug"
    atomic_write_json(cp, doc)
    print(f"[cell done] {tracker_name}/{condition_id}: {len(out)} clips, "
          f"{elapsed:.1f}s, errors={errors}", flush=True)
    return f"[cell done] {tracker_name}/{condition_id}: {elapsed:.1f}s errors={errors}"


def _worker(payload: dict) -> str:
    mode = payload["mode"]
    try:
        if mode == "baseline":
            return run_baseline(payload["tracker"], Path(payload["manifest_path"]),
                                Path(payload["dataset_dir"]), Path(payload["results_dir"]),
                                force=bool(payload.get("force", False)))
        return run_cell(payload["tracker"], payload["condition"], Path(payload["manifest_path"]),
                        Path(payload["dataset_dir"]), Path(payload["results_dir"]),
                        force=bool(payload.get("force", False)),
                        limit_clips=payload.get("limit_clips"))
    except Exception:
        return f"[TASK FAILED] {payload}: {traceback.format_exc()}"


def task_payload(mode: str, tracker: str, condition: str | None,
                 manifest_path: Path, dataset_dir: Path, results_dir: Path,
                 force: bool = False, limit_clips: int | None = None) -> dict:
    return {"mode": mode, "tracker": tracker, "condition": condition,
            "manifest_path": str(manifest_path), "dataset_dir": str(dataset_dir),
            "results_dir": str(results_dir), "force": bool(force),
            "limit_clips": limit_clips}


__all__ = ["run_baseline", "run_cell", "load_baseline", "baseline_paths", "cell_path",
           "task_payload", "_worker", "atomic_write_json", "project_root"]
