"""Command line interface for the Pitch Consistency Benchmark."""
from __future__ import annotations

# Keep numeric libraries single-threaded in every worker.  Nebula's Rust DLL
# controls its own thread pool and is not affected by these variables.
import os

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")
os.environ.setdefault("PCB_TORCH_THREADS", "1")
os.environ.setdefault("PYTHONWARNINGS", "ignore")

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from . import __version__, config
from .manifest import build_manifest, default_dataset_dir, default_project_root


_TRACKER_PRIORITY = {"nebula": 0, "swipe": 1, "astra": 2, "dio": 3,
                     "praat": 4, "rapt": 5, "shs": 7,
                     "pyin": 8, "harvest": 9}


def _resolve_trackers(names: list[str] | None) -> list[str]:
    from .adapters import EVALUATED_TRACKERS
    if not names or names == ["all"]:
        return list(EVALUATED_TRACKERS)
    return list(names)


def _resolve_conditions(names: list[str] | None) -> list[str]:
    if not names or names == ["all"]:
        return [c.id for c in config.CONDITIONS]
    out: list[str] = []
    for n in names:
        if n == "geometry":
            out.extend(config.GEOMETRY_IDS)
        elif n == "interference":
            out.extend(config.INTERFERENCE_IDS)
        elif n in config.CONDITION_BY_ID:
            out.append(n)
        elif n == "clean":
            out.append(config.CONTROL_ID)
        else:
            raise SystemExit(f"unknown condition {n!r}")
    # preserve design order, drop duplicates
    seen = set()
    return [x for x in out if not (x in seen or seen.add(x))]


def cmd_manifest(args: argparse.Namespace) -> int:
    root = Path(args.root).resolve()
    dataset = Path(args.dataset).resolve() if args.dataset else default_dataset_dir().resolve()
    out = Path(args.manifest) if args.manifest else root / "data" / "source_manifest.json"
    doc = build_manifest(dataset, out)
    print(f"manifest: {len(doc['clips'])} clips, {doc['audio_seconds']:.1f}s, "
          f"{len(doc['corpora'])} corpora -> {out}")
    print(f"manifest_digest: {doc['manifest_digest']}")
    return 0


def cmd_trackers(args: argparse.Namespace) -> int:
    from .adapters import TRACKER_METADATA
    for k, m in TRACKER_METADATA.items():
        flag = "evaluated" if m.evaluated else "optional"
        print(f"{k:9s} {m.display:22s} [{flag:9s}] {m.operating_point}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    import json
    from .runner import task_payload, _worker
    root = Path(args.root).resolve()
    dataset = Path(args.dataset).resolve() if args.dataset else default_dataset_dir().resolve()
    manifest = Path(args.manifest).resolve() if args.manifest else root / "data" / "source_manifest.json"
    results = Path(args.results).resolve() if args.results else root / "results"
    if not manifest.exists():
        doc = build_manifest(dataset, manifest)
        print(f"[manifest built] {doc['clip_count']} clips", flush=True)
    trackers = _resolve_trackers(args.trackers)
    conditions = _resolve_conditions(args.conditions)
    if args.limit_clips and args.no_baseline_cache:
        raise SystemExit("--limit-clips debug runs cannot safely overwrite full baseline caches")
    tasks: list[dict] = []
    for tr in trackers:
        tasks.append(task_payload("baseline", tr, None, manifest, dataset, results,
                                  force=args.force_baseline))
    cells: list[dict] = []
    # slow trackers first for load balancing; within tracker keep design order
    for tr in sorted(trackers, key=lambda t: _TRACKER_PRIORITY.get(t, 99)):
        for cid in conditions:
            if cid == config.CONTROL_ID:
                continue
            cells.append(task_payload("cell", tr, cid, manifest, dataset, results,
                                       force=args.force, limit_clips=args.limit_clips))
    t0 = time.time()
    failures: list[str] = []
    workers = max(1, int(args.workers))
    print(f"[pcb {__version__}] {len(trackers)} trackers x ({len(cells)} probe cells + baseline); "
          f"workers={workers}; results={results}", flush=True)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_worker, t): t for t in tasks}
        for fut in as_completed(futs):
            try:
                msg = fut.result()
            except Exception as e:
                msg = f"[TASK EXCEPTION] {futs[fut]}: {e!r}"
            print(msg, flush=True)
            if msg.startswith("[TASK FAILED]") or msg.startswith("[TASK EXCEPTION]") \
                    or "[clip error]" in msg:
                failures.append(msg[:300])
        if not args.baseline_only:
            futs = {ex.submit(_worker, t): t for t in cells}
            for fut in as_completed(futs):
                try:
                    msg = fut.result()
                except Exception as e:
                    msg = f"[TASK EXCEPTION] {futs[fut]}: {e!r}"
                print(msg, flush=True)
                if msg.startswith("[TASK FAILED]") or msg.startswith("[TASK EXCEPTION]") \
                        or "errors=" in msg and "errors=0" not in msg:
                    failures.append(msg[:300])
    print(f"[pcb run finished] elapsed={time.time() - t0:.1f}s failures={len(failures)}", flush=True)
    if failures:
        print("\n".join(failures[:10]), file=sys.stderr)
        return 1
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    from .scoring import run_scoring
    root = Path(args.root).resolve()
    results = Path(args.results).resolve() if args.results else root / "results"
    manifest = Path(args.manifest).resolve() if args.manifest else root / "data" / "source_manifest.json"
    out = Path(args.out).resolve() if args.out else results / "summary.json"
    run_scoring(manifest, results, out, n_boot=args.bootstrap, seed=args.seed)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    from .report import build_report
    root = Path(args.root).resolve()
    build_report(root, results_dir=Path(args.results).resolve() if args.results else root / "results",
                 reports_dir=Path(args.reports).resolve() if args.reports else root / "reports")
    return 0


def cmd_all(args: argparse.Namespace) -> int:
    rc = cmd_score(args)
    if rc:
        return rc
    return cmd_report(args)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="pcb", description="Pitch Consistency Benchmark v1.0")
    p.add_argument("--version", action="version", version=config.VERSION)
    sub = p.add_subparsers(dest="command", required=True)
    for name, func in (("manifest", cmd_manifest), ("trackers", cmd_trackers),
                       ("run", cmd_run), ("score", cmd_score), ("report", cmd_report),
                       ("all", cmd_all)):
        sp = sub.add_parser(name)
        sp.set_defaults(func=func)
        if name != "trackers":
            sp.add_argument("--root", default=str(default_project_root()))
            sp.add_argument("--dataset", default=None)
            sp.add_argument("--manifest", default=None)
            sp.add_argument("--results", default=None)
        if name == "manifest":
            continue
        if name == "run":
            sp.add_argument("--trackers", nargs="+", default=None)
            sp.add_argument("--conditions", nargs="+", default=None)
            sp.add_argument("--workers", type=int, default=4)
            sp.add_argument("--force", action="store_true", help="recompute cells")
            sp.add_argument("--force-baseline", action="store_true")
            sp.add_argument("--baseline-only", action="store_true")
            sp.add_argument("--limit-clips", type=int, default=None,
                            help="debug only; writes cells with status=debug")
            sp.add_argument("--no-baseline-cache", action="store_true")
        if name in ("score", "all"):
            sp.add_argument("--out", default=None)
            sp.add_argument("--bootstrap", type=int, default=config.N_BOOT)
            sp.add_argument("--seed", type=int, default=config.BOOT_SEED)
        if name in ("report", "all"):
            sp.add_argument("--reports", default=None)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args) or 0)



