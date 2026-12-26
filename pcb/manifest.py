"""Deterministic source-clip manifest over the official clean test split."""
from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from . import config


def sha256_file(path: os.PathLike | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class Clip:
    index: int
    corpus: str
    clip: str
    relpath: str
    sha256: str
    frames: int
    sample_rate: int
    duration_s: float

    @property
    def key(self) -> str:
        return f"{self.corpus}/{self.clip}"


def default_project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def default_dataset_dir() -> Path:
    env = os.environ.get("PCB_DATASET")
    if env:
        return Path(env)
    return default_project_root().parent / "f0_benchmark" / "dataset" / "eval"


def build_manifest(dataset_dir: Path | None = None, out: Path | None = None) -> dict:
    dataset_dir = Path(dataset_dir) if dataset_dir else default_dataset_dir()
    clips: list[Clip] = []
    idx = 0
    for corpus_dir in sorted(p for p in dataset_dir.iterdir() if p.is_dir()):
        audio_dir = corpus_dir / "test" / "audio" / "identity"
        if not audio_dir.is_dir():
            continue
        for f in sorted(audio_dir.glob("*.flac")):
            info = sf.info(str(f))
            if info.samplerate != config.SR or info.channels != 1:
                raise ValueError(f"unexpected audio format: {f} ({info})")
            rec = Clip(
                index=idx, corpus=corpus_dir.name, clip=f.stem,
                relpath=f.relative_to(dataset_dir).as_posix(),
                sha256=sha256_file(f), frames=int(info.frames),
                sample_rate=int(info.samplerate), duration_s=float(info.duration),
            )
            clips.append(rec)
            idx += 1
    if not clips:
        raise FileNotFoundError(f"no clean test FLACs under {dataset_dir}")
    digest = hashlib.sha256(
        "\n".join(f"{c.relpath}\t{c.sha256}" for c in clips).encode("utf-8")
    ).hexdigest()
    corpora: dict[str, dict] = {}
    for corpus in sorted({c.corpus for c in clips}):
        members = [c for c in clips if c.corpus == corpus]
        corpora[corpus] = {
            "clips": len(members),
            "audio_seconds": round(sum(c.duration_s for c in members), 6),
            "frames": sum(c.frames for c in members),
        }
    doc = {
        "schema": "pcb-source-manifest-v1",
        "benchmark_version": config.VERSION,
        "source": {
            "name": "lars76/pitch-benchmark v2.1 eval, clean test split",
            "snapshot_commit": "9d6bab2",
            "split": "test/audio/identity",
            "license_note": "Original dataset is CC BY-NC-SA 4.0 (research use only); "
                            "PCB redistributes only paths/hashes, not audio.",
        },
        "sample_rate": config.SR,
        "hop_samples": config.HOP,
        "clip_count": len(clips),
        "audio_seconds": round(sum(c.duration_s for c in clips), 6),
        "manifest_digest": digest,
        "corpora": corpora,
        "clips": [{
            "index": c.index, "corpus": c.corpus, "clip": c.clip, "key": c.key,
            "relpath": c.relpath, "sha256": c.sha256, "frames": c.frames,
            "sample_rate": c.sample_rate, "duration_s": c.duration_s,
        } for c in clips],
    }
    doc["design"] = config.design_document()
    if out is not None:
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return doc


def load_manifest(path: Path | None = None) -> dict:
    path = Path(path) if path else default_project_root() / "data" / "source_manifest.json"
    return json.loads(path.read_text(encoding="utf-8"))


def records(doc: dict) -> list[Clip]:
    return [Clip(**{k: c[k] for k in Clip.__dataclass_fields__}) for c in doc["clips"]]


def load_audio(dataset_dir: Path, rec: Clip | dict) -> np.ndarray:
    if isinstance(rec, dict):
        rec = Clip(**{k: rec[k] for k in Clip.__dataclass_fields__})
    x, sr = sf.read(str(Path(dataset_dir) / rec.relpath), dtype="float32",
                    always_2d=False)
    if sr != config.SR or x.ndim != 1 or len(x) != rec.frames:
        raise ValueError(f"audio mismatch for {rec.key}")
    return np.ascontiguousarray(x, dtype=np.float32)

