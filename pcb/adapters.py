"""Tracker adapters for the Pitch Consistency Benchmark.

Classic trackers reuse the official pitch-benchmark v2.1 wrappers unchanged.
Neural trackers and classical wrappers use the official alignment rules and
one fixed, documented operating point. External models are resolved from
environment variables or the local third_party directory; no threshold is
calibrated or tuned on any transform.
"""
from __future__ import annotations

import ctypes
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from . import config
from .metrics import PitchTrack


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def official_src() -> Path:
    env = os.environ.get("PCB_PITCH_BENCHMARK_SRC")
    if env:
        return Path(env)
    return project_root().parent / "f0_benchmark" / "pitch_benchmark_src"


def astra_src() -> Path:
    env = os.environ.get("PCB_ASTRA_SRC")
    if env:
        return Path(env)
    return project_root() / "third_party" / "AstraF0"


def nebula_dll_path() -> Path:
    env = os.environ.get("PCB_NEBULA_DLL")
    if env:
        return Path(env)
    return project_root() / "third_party" / "nebula-win-x64-avx" / "nebula.dll"


def _ensure_official_on_path() -> None:
    s = str(official_src())
    if s not in sys.path:
        sys.path.insert(0, s)


def _canonical_clip(pitch: np.ndarray, voiced: np.ndarray) -> PitchTrack:
    pitch = np.asarray(pitch, dtype=np.float64).copy()
    voiced = np.asarray(voiced, dtype=bool).copy()
    bad = ~np.isfinite(pitch) | ~np.isfinite(voiced.astype(float))
    voiced &= ~bad
    voiced &= pitch > 0
    pitch[~voiced] = 0.0
    pitch[voiced] = np.clip(pitch[voiced], config.FMIN, config.FMAX)
    return PitchTrack(pitch=pitch, voiced=voiced)


class BaseTracker:
    name = ""

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        raise NotImplementedError


class AstraTracker(BaseTracker):
    name = "astra"
    _model = None

    def _load(self):
        if AstraTracker._model is None:
            import torch
            torch.set_num_threads(int(os.environ.get("PCB_TORCH_THREADS", "1")))
            src = str(astra_src())
            if src not in sys.path:
                sys.path.insert(0, src)
            from astraf0 import AstraF0
            model = AstraF0()
            model.eval()
            AstraTracker._model = model
        return AstraTracker._model

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        import torch
        _ensure_official_on_path()
        from resampling import resample_to_grid
        model = self._load()
        x = torch.from_numpy(np.ascontiguousarray(audio, dtype=np.float32))
        with torch.inference_mode():
            hz, conf = model(x, int(sr), threshold=0.0, period_weight=0.0)
        hz = np.asarray(hz.detach().cpu().numpy().reshape(-1), dtype=np.float64)
        conf = np.clip(np.asarray(conf.detach().cpu().numpy().reshape(-1),
                                  dtype=np.float64), 0.0, 1.0)
        n_src = len(hz)
        times = np.arange(n_src, dtype=np.float64) * (160.0 / 16000.0)
        n_out = len(audio) // config.HOP
        target = np.arange(n_out, dtype=np.float64) * config.GRID_S
        ap, ac = resample_to_grid(hz, conf, times, target, voicing_kind="linear")
        # AstraF0 README default: threshold=0.06, period_weight=0.
        voiced = (ac > 0.06) & (ap > 0)
        return _canonical_clip(ap, voiced)


class FCPEGPUTracker(BaseTracker):
    """FCPE neural F0 tracker on CUDA GPU.

    Mirrors the official pitch-benchmark v2.1 FCPE adapter exactly (bundled
    fcpe_c_v001.pt, local_argmax decoder, band mask 32.7-1200 Hz, default
    aligned-confidence threshold 0.50) but runs the PyTorch forward pass and
    mel front-end on CUDA in float32 instead of CPU.
    """

    name = "fcpe"
    _model = None
    _band = None
    _device = None

    def _load(self):
        if FCPEGPUTracker._model is None:
            import contextlib
            import io
            import torch
            if not torch.cuda.is_available():
                raise RuntimeError("FCPE GPU run requested but torch.cuda is unavailable")
            device = torch.device(os.environ.get("PCB_FCPE_DEVICE", "cuda"))
            with contextlib.redirect_stdout(io.StringIO()):
                model = torchfcpe_spawn(device=str(device))
            model.eval()
            sr_model = int(model.get_model_sr())
            hop = int(model.get_hop_size())
            hz = 10.0 * 2.0 ** (model.model.cent_table.detach().cpu().numpy() / 1200.0)
            band = torch.from_numpy((hz >= config.FMIN) & (hz <= config.FMAX))
            FCPEGPUTracker._model = model
            FCPEGPUTracker._band = band.to(device)
            FCPEGPUTracker._device = device
            FCPEGPUTracker._meta = (sr_model, hop)
        return FCPEGPUTracker._model

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        import torch
        _ensure_official_on_path()
        from resampling import resample_to_grid
        model = self._load()
        device = FCPEGPUTracker._device
        band = FCPEGPUTracker._band
        sr_model, hop = FCPEGPUTracker._meta
        x = np.ascontiguousarray(audio, dtype=np.float32)
        if int(sr) != sr_model:
            from algorithms.base import resample_audio
            x = np.ascontiguousarray(resample_audio(x, int(sr), sr_model), dtype=np.float32)
        with torch.inference_mode():
            xt = torch.from_numpy(x).to(device=device, dtype=torch.float32)[None, :, None]
            mel = model.wav2mel(xt, sr_model)
            latent = model.model(mel) * band
            cents = model.model.latent2cents_local_decoder(latent, mask=False)
            pitch = model.model.cent_to_f0(cents)[0, :, 0].detach().cpu().numpy().astype(np.float64)
            confidence = latent.amax(dim=-1)[0].detach().cpu().numpy().astype(np.float64)
        # Official ContinuousPitchAlgorithm._extract_all path:
        # sanity-check native output, resample to the shared 16 ms grid with
        # linear confidence interpolation, then apply its default threshold.
        confidence = np.clip(confidence, 0.0, 1.0)
        bad = ~(np.isfinite(pitch) & np.isfinite(confidence))
        pitch = np.where(bad, 0.0, pitch)
        confidence = np.where(bad, 0.0, confidence)
        valid_native = (confidence > 0) & (pitch > 0)
        pitch = np.where(valid_native, np.clip(pitch, config.FMIN, config.FMAX), 0.0)
        confidence = np.where(valid_native, confidence, 0.0)
        times = np.arange(len(pitch), dtype=np.float64) * (hop / float(sr_model))
        n_out = len(audio) // config.HOP
        target = np.arange(n_out, dtype=np.float64) * config.GRID_S
        ap, ac = resample_to_grid(pitch, confidence, times, target, voicing_kind="linear")
        voiced = (ac >= 0.5) & (ap > 0)
        return _canonical_clip(ap, voiced)


def torchfcpe_spawn(device: str):
    """Import and spawn the bundled torchfcpe inference model."""
    from torchfcpe import spawn_bundled_infer_model
    return spawn_bundled_infer_model(device=device)



class NebulaTracker(BaseTracker):
    name = "nebula"
    _fns = None

    def _load(self):
        if NebulaTracker._fns is None:
            path = nebula_dll_path()
            if not path.exists():
                raise FileNotFoundError(f"Nebula DLL not found: {path}")
            lib = ctypes.CDLL(str(path))
            count = lib.nebula_frame_count
            count.argtypes = [ctypes.c_size_t, ctypes.c_uint32, ctypes.c_double]
            count.restype = ctypes.c_size_t
            track = lib.nebula_track
            track.argtypes = [ctypes.POINTER(ctypes.c_double), ctypes.c_size_t,
                              ctypes.c_uint32, ctypes.c_double,
                              ctypes.POINTER(ctypes.c_double), ctypes.c_size_t]
            track.restype = ctypes.c_int32
            NebulaTracker._fns = (count, track)
        return NebulaTracker._fns

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        _ensure_official_on_path()
        from resampling import resample_to_grid
        count, track = self._load()
        x = np.ascontiguousarray(audio, dtype=np.float64)
        sr = int(sr)
        hop_ms = 5.0
        n = int(count(x.size, sr, hop_ms))
        if n < 1:
            raise RuntimeError("nebula_frame_count returned 0")
        hz = np.zeros(n, dtype=np.float64)
        rc = track(x.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), x.size, sr,
                   hop_ms, hz.ctypes.data_as(ctypes.POINTER(ctypes.c_double)), n)
        if rc != 0:
            raise RuntimeError(f"nebula_track returned {rc}")
        times = np.arange(n, dtype=np.float64) * (hop_ms / 1000.0)
        per = (hz > 0).astype(np.float64)
        n_out = len(audio) // config.HOP
        target = np.arange(n_out, dtype=np.float64) * config.GRID_S
        # Binary voicing is resampled with nearest-neighbour, never linearly.
        ap, av = resample_to_grid(hz, per, times, target, voicing_kind="nearest")
        return _canonical_clip(ap, av > 0.5)


class OfficialTracker(BaseTracker):
    """Run one of the official pitch-benchmark classic adapters at its default."""

    def __init__(self, name: str):
        self.name = name
        _ensure_official_on_path()
        import algorithms
        cls = algorithms.get_algorithm(self._official_name())
        self.algo = cls(sample_rate=config.SR, hop_size=config.HOP,
                        fmin=config.FMIN, fmax=config.FMAX)

    _OFFICIAL = {
        "praat": "Praat", "dio": "DIO", "harvest": "Harvest",
        "rapt": "RAPT", "pyin": "pYIN", "shs": "SHS", "swipe": "SWIPE",
        "reaper": "REAPER", "yaapt": "YAAPT", "swift": "SwiftF0",
    }

    def _official_name(self) -> str:
        return self._OFFICIAL[self.name]

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        if int(sr) != config.SR:
            raise ValueError("official adapters are configured for 16 kHz")
        results = self.algo.extract_pitch(audio)
        if len(results) != 1:
            raise RuntimeError("expected one default operating point")
        pitch, voiced = results[0]
        return _canonical_clip(np.asarray(pitch, dtype=np.float64),
                               np.asarray(voiced, dtype=bool))


@dataclass(frozen=True)
class TrackerMeta:
    id: str
    display: str
    family: str
    release: str
    operating_point: str
    source: str
    evaluated: bool = True


TRACKER_METADATA: dict[str, TrackerMeta] = {
    "astra": TrackerMeta(
        "astra", "AstraF0", "neural", "KdaiP/AstraF0 main f1b4d62",
        "provider default threshold 0.06 (>), period_weight=0.0; confidence linearly aligned to 16 ms",
        "local upstream snapshot; weights astraf0.pt"),
    "nebula": TrackerMeta(
        "nebula", "Nebula (Rust AVX)", "probabilistic DSP", "nebula-win-x64-avx",
        "native binary voiced decision (Hz>0); no confidence; nearest-neighbour alignment",
        "user-provided Rust AVX DLL, nebula_track at hop_ms=5.0"),
    "fcpe": TrackerMeta(
        "fcpe", "FCPE (CUDA GPU)", "neural",
        "torchfcpe 0.0.4 bundled fcpe_c_v001.pt",
        "official pitch-benchmark v2.1 FCPE adapter: local_argmax decoder, band mask 32.7-1200 Hz, default aligned-confidence threshold 0.50; CUDA float32 forward pass and mel frontend on GPU; linear confidence alignment",
        "torchfcpe.spawn_bundled_infer_model on NVIDIA GeForce RTX 3070 Laptop GPU (CUDA 12.6, PyTorch 2.6.0+cu126)"),
    "swift": TrackerMeta(
        "swift", "SwiftF0", "lightweight neural",
        "swift-f0 0.3.0 (ONNX Runtime 1.32.0)",
        "official pitch-benchmark v2.1 SwiftF0 adapter: SAMPLE_RATE 16 kHz, ONNX CPU threads=1, default aligned-confidence threshold 0.50; linear confidence alignment",
        "swift_f0.SwiftF0 CPU detect with the package's bundled model.onnx"),
    "praat": TrackerMeta(
        "praat", "Praat", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.60; Praat autocorrelation defaults",
        "parselmouth Sound.to_pitch, 16 kHz, floor 32.7 Hz, ceiling 1200 Hz"),
    "dio": TrackerMeta(
        "dio", "DIO", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.475; WORLD DIO + StoneMask",
        "pyworld, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz", evaluated=False),
    "rapt": TrackerMeta(
        "rapt", "RAPT", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.325; voice_bias mapped to -0.6..0.7",
        "SPro/PySPTK RAPT at 16 kHz, 32.7-1200 Hz"),
    "swipe": TrackerMeta(
        "swipe", "SWIPE", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.45; threshold mapped to 0.2..0.5",
        "SPro/PySPTK SWIPE at 16 kHz, 32.7-1200 Hz"),
    "shs": TrackerMeta(
        "shs", "SHS", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.50 on aligned strength",
        "parselmouth Sound.to_pitch_shs, 16 kHz, 32.7-1200 Hz"),
    "harvest": TrackerMeta(
        "harvest", "Harvest", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official wrapper default; WORLD Harvest", "pyworld", evaluated=False),
    "pyin": TrackerMeta(
        "pyin", "pYIN", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.025; librosa.pyin defaults",
        "librosa.pyin, 16 kHz, 32.7-1200 Hz", evaluated=False),
}

EVALUATED_TRACKERS: tuple[str, ...] = tuple(k for k, v in TRACKER_METADATA.items() if v.evaluated)

_CUSTOM: dict[str, Callable[[], BaseTracker]] = {
    "astra": AstraTracker, "nebula": NebulaTracker, "fcpe": FCPEGPUTracker,
}


def create_tracker(name: str) -> BaseTracker:
    if name in _CUSTOM:
        return _CUSTOM[name]()
    if name in OfficialTracker._OFFICIAL:
        return OfficialTracker(name)
    raise KeyError(f"unknown tracker {name!r}")


def tracker_info_document() -> dict:
    out = {}
    for k, m in TRACKER_METADATA.items():
        out[k] = {
            "display": m.display, "family": m.family, "release": m.release,
            "operating_point": m.operating_point, "source": m.source,
            "evaluated": m.evaluated,
        }
    out["_settings"] = {
        "shared_pitch_range_hz": [config.FMIN, config.FMAX],
        "sample_rate": config.SR,
        "hop_size": config.HOP,
        "canonical_grid_s": config.GRID_S,
    }
    return out
