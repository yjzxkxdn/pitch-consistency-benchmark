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


def rmvpe_weights_path() -> Path:
    env = os.environ.get("PCB_RMVPE_WEIGHTS")
    if env:
        return Path(env)
    return project_root() / "third_party" / "rmvpe" / "rmvpe.pt"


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


class RMVPEGPUTracker(BaseTracker):
    """Official benchmark RMVPE extractor with its forward pass on CUDA.

    Keeps the official pitch-benchmark v2.1 E2E0 architecture, state-dict
    verification, 10 ms model clock, 32.7-1200 Hz band mask, local weighted
    cents decoder, alignment/chunking rules and default aligned-periodicity
    threshold 0.425 (>=).  The model and its mel front-end run in float32 on
    CUDA; no threshold or decoding rule is changed.
    """

    name = "rmvpe"
    _model = None
    _device = None
    _weights_sha256 = "6d62215f4306e3ca278246188607209f09af3dc77ed4232efdd069798c4ec193"

    def _load(self):
        if RMVPEGPUTracker._model is None:
            import hashlib
            import torch
            if not torch.cuda.is_available():
                raise RuntimeError("RMVPE GPU run requested but torch.cuda is unavailable")
            path = rmvpe_weights_path()
            if not path.is_file():
                raise FileNotFoundError(
                    f"RMVPE checkpoint not found: {path}; set PCB_RMVPE_WEIGHTS")
            h = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
                    h.update(block)
            if h.hexdigest() != self._weights_sha256:
                raise RuntimeError(f"RMVPE checkpoint digest mismatch: {h.hexdigest()}")
            _ensure_official_on_path()
            from algorithms.rmvpe import E2E0
            device = torch.device(os.environ.get("PCB_RMVPE_DEVICE", "cuda"))
            model = E2E0()
            state = torch.load(str(path), map_location="cpu", weights_only=True)
            missing, _unexpected = model.load_state_dict(state, strict=False)
            if missing:
                raise RuntimeError(
                    f"RMVPE checkpoint does not fit E2E0: {len(missing)} missing parameters")
            model = model.eval().to(device)
            RMVPEGPUTracker._model = model
            RMVPEGPUTracker._device = device
        return RMVPEGPUTracker._model

    def _raw(self, audio: np.ndarray, sr: int):
        """RMVPE raw path: 16 kHz mel -> GPU E2E0 -> official cents decode."""
        import torch
        from algorithms.base import resample_audio, salience_band_mask
        from algorithms.rmvpe import (
            CENTS_MAPPING, MODEL_HOP_LENGTH, MODEL_SAMPLE_RATE, frame_times,
            to_local_average_cents,
        )
        audio16 = resample_audio(np.asarray(audio, dtype=np.float32), int(sr), MODEL_SAMPLE_RATE)
        xt = torch.from_numpy(np.ascontiguousarray(audio16, dtype=np.float32)).to(self._device)
        with torch.inference_mode():
            salience = self._model(xt).squeeze(0).detach().cpu().numpy()
        salience = np.where(salience_band_mask(CENTS_MAPPING, config.FMIN, config.FMAX),
                            salience, 0.0)
        cents = to_local_average_cents(salience)
        f0 = np.where(cents != 0, 10.0 * 2.0 ** (cents / 1200.0), 0.0)
        periodicity = np.max(salience, axis=1)
        times = frame_times(len(f0), MODEL_HOP_LENGTH, MODEL_SAMPLE_RATE)
        return times, f0, periodicity

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        import torch
        _ensure_official_on_path()
        from resampling import resample_to_grid
        self._load()
        sr = int(sr)
        x = np.ascontiguousarray(audio, dtype=np.float32)
        if x.ndim != 1 or x.size == 0:
            raise ValueError("RMVPE expects non-empty mono audio")
        if not np.isfinite(x).all() or np.any(np.abs(x) > 1.0):
            raise ValueError("RMVPE audio must be finite and normalised to [-1, 1]")
        # Same 20 s windows / 1 s context overlap as the official ContinuousPitchAlgorithm.
        chunk = max(config.HOP, int(20.0 * sr) // config.HOP * config.HOP)
        overlap = max(config.HOP, int(1.0 * sr) // config.HOP * config.HOP)
        n = len(x)
        if n <= chunk:
            times, pitch, periodicity = self._raw(x, sr)
        else:
            all_t, all_p, all_q = [], [], []
            start = 0
            while start < n:
                end = min(start + chunk, n)
                cs = max(0, start - overlap)
                ce = min(n, end + overlap)
                t, p, q = self._raw(x[cs:ce], sr)
                t = np.asarray(t, dtype=float) + cs / float(sr)
                ts = t * sr
                lo = start - 0.5
                hi = np.inf if end >= n else end - 0.5
                keep = (ts >= lo) & (ts < hi)
                all_t.append(t[keep]); all_p.append(np.asarray(p)[keep]); all_q.append(np.asarray(q)[keep])
                start = end
            times = np.concatenate(all_t)
            pitch = np.concatenate(all_p)
            periodicity = np.concatenate(all_q)
        # Official PitchAlgorithm._sanity_check, then ContinuousPitchAlgorithm alignment.
        pitch = np.asarray(pitch, dtype=np.float64).copy()
        periodicity = np.asarray(periodicity, dtype=np.float64).copy()
        unusable = ~(np.isfinite(pitch) & np.isfinite(periodicity))
        pitch[unusable] = 0.0
        periodicity[unusable] = 0.0
        voiced_native = (periodicity > 0) & (pitch > 0)
        pitch[~voiced_native] = 0.0
        periodicity[~voiced_native] = 0.0
        pitch[voiced_native] = np.clip(pitch[voiced_native], config.FMIN, config.FMAX)
        periodicity = np.clip(periodicity, 0.0, 1.0)
        n_out = n // config.HOP
        target = np.arange(n_out, dtype=np.float64) * config.GRID_S
        ap, ac = resample_to_grid(pitch, periodicity, times, target, voicing_kind="linear")
        # RMVPE official default threshold = 0.425, applied as confidence >= threshold.
        voiced = (ac >= 0.425) & (ap > 0)
        return _canonical_clip(ap, voiced)


class TorchCREPEGPUTracker(BaseTracker):
    """Official pitch-benchmark TorchCREPE full model with CUDA inference.

    Preserves the official torchcrepe 0.0.24 ``full`` weights, 16 kHz input,
    256-sample hop, 256-frame batches, Viterbi decoder, fmin/fmax handling,
    periodicity definition, linear confidence alignment and default threshold
    0.525.  Only the device passed to ``torchcrepe.predict`` changes from CPU
    to CUDA (float32); the adapter is otherwise the official wrapper semantics.
    """

    name = "torchcrepe"
    _device = None
    _weights_sha256 = "133225604dedd2e4005f8bbd1bd0a2ec073ba8b7a6cd31ff6d5edbbfa3539986"

    def _load(self):
        if TorchCREPEGPUTracker._device is None:
            import hashlib
            import torch
            import torchcrepe
            if not torch.cuda.is_available():
                raise RuntimeError("TorchCREPE GPU run requested but torch.cuda is unavailable")
            asset = Path(torchcrepe.__file__).resolve().parent / "assets" / "full.pth"
            h = hashlib.sha256()
            with asset.open("rb") as f:
                for block in iter(lambda: f.read(8 * 1024 * 1024), b""):
                    h.update(block)
            if h.hexdigest() != self._weights_sha256:
                raise RuntimeError(f"TorchCREPE full.pth digest mismatch: {h.hexdigest()}")
            device = torch.device(os.environ.get("PCB_TORCHCREPE_DEVICE", "cuda"))
            if torchcrepe.infer.__dict__.get("capacity") != "full" or not hasattr(torchcrepe.infer, "model"):
                torchcrepe.load.model(str(device), "full")
            else:
                torchcrepe.infer.model = torchcrepe.infer.model.to(device)
            torchcrepe.infer.model.eval()
            TorchCREPEGPUTracker._device = device
        return TorchCREPEGPUTracker._device

    def extract(self, audio: np.ndarray, sr: int = config.SR) -> PitchTrack:
        import torch
        import torchcrepe
        _ensure_official_on_path()
        from resampling import frame_times, resample_to_grid
        device = self._load()
        if int(sr) != config.SR:
            raise ValueError("official TorchCREPE wrapper is configured for 16 kHz")
        x = np.ascontiguousarray(audio, dtype=np.float32)
        at = torch.from_numpy(x).unsqueeze(0)
        with torch.inference_mode():
            pitch_t, period_t = torchcrepe.predict(
                at, config.SR, config.HOP, config.FMIN, config.FMAX,
                model="full", return_periodicity=True,
                decoder=torchcrepe.decode.viterbi, device=str(device),
                batch_size=256, pad=True,
            )
        pitch = pitch_t.squeeze(0).cpu().numpy().astype(np.float64, copy=True)
        periodicity = period_t.squeeze(0).cpu().numpy().astype(np.float64, copy=True)
        # Official ContinuousPitchAlgorithm._sanity_check.
        unusable = ~(np.isfinite(pitch) & np.isfinite(periodicity))
        pitch[unusable] = 0.0
        periodicity[unusable] = 0.0
        native_voiced = (periodicity > 0) & (pitch > 0)
        pitch[~native_voiced] = 0.0
        periodicity[~native_voiced] = 0.0
        pitch[native_voiced] = np.clip(pitch[native_voiced], config.FMIN, config.FMAX)
        periodicity = np.clip(periodicity, 0.0, 1.0)
        hop16k = int(config.HOP * torchcrepe.SAMPLE_RATE / config.SR)
        times = frame_times(len(pitch), hop16k, torchcrepe.SAMPLE_RATE)
        n_out = len(x) // config.HOP
        target = np.arange(n_out, dtype=np.float64) * config.GRID_S
        ap, ac = resample_to_grid(pitch, periodicity, times, target, voicing_kind="linear")
        # Official TorchCREPE default threshold = 0.525, applied as confidence >= threshold.
        voiced = (ac >= 0.525) & (ap > 0)
        return _canonical_clip(ap, voiced)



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
    "rmvpe": TrackerMeta(
        "rmvpe", "RMVPE (CUDA GPU)", "neural",
        "lj1995 RMVPE rmvpe.pt (SHA-256 6d62215f...c4ec193)",
        "official pitch-benchmark v2.1 RMVPE adapter: E2E0 DeepU-Net+BiGRU, 10 ms native frames, band mask 32.7-1200 Hz, local weighted-average cents decoder, official default aligned-periodicity threshold 0.425 (>=), linear alignment; CUDA float32 forward pass and mel frontend on GPU",
        "algorithms.rmvpe.E2E0 loaded from the official checkpoint on NVIDIA GeForce RTX 3070 Laptop GPU (CUDA 12.6, PyTorch 2.6.0+cu126)"),
    "torchcrepe": TrackerMeta(
        "torchcrepe", "TorchCREPE (CUDA GPU)", "neural",
        "torchcrepe 0.0.24 bundled full.pth (SHA-256 13322560...3539986)",
        "official pitch-benchmark v2.1 TorchCREPE adapter: full-capacity CREPE model, 16 kHz, 16 ms hop, batch_size 256, Viterbi decoder, 32.7-1200 Hz, default aligned-periodicity threshold 0.525; CUDA float32 inference, linear confidence alignment",
        "torchcrepe.predict(device='cuda:0', batch_size=256, pad=True) on NVIDIA GeForce RTX 3070 Laptop GPU (CUDA 12.6, PyTorch 2.6.0+cu126); official wrapper semantics with inference moved from CPU to GPU"),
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
        "pyworld DIO + StoneMask, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz"),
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
        "official pitch-benchmark v2.1 wrapper: WORLD Harvest, frame_period 16 ms, floor 32.7 Hz, ceiling 1200 Hz; binary voicing with nearest-neighbour alignment",
        "pyworld.harvest on CPU, 16 kHz mono; no threshold tuning"),
    "pyin": TrackerMeta(
        "pyin", "pYIN", "signal processing", "official pitch-benchmark v2.1 wrapper",
        "official default threshold 0.025; librosa.pyin defaults",
        "librosa.pyin, 16 kHz, 32.7-1200 Hz", evaluated=False),
}

EVALUATED_TRACKERS: tuple[str, ...] = tuple(k for k, v in TRACKER_METADATA.items() if v.evaluated)

_CUSTOM: dict[str, Callable[[], BaseTracker]] = {
    "astra": AstraTracker, "nebula": NebulaTracker, "fcpe": FCPEGPUTracker,
    "rmvpe": RMVPEGPUTracker, "torchcrepe": TorchCREPEGPUTracker,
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
