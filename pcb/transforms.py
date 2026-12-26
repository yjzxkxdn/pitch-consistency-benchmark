"""Exact geometric probes and reproducible additive-interference probes.

All randomness is derived from SHA-256 of stable identifiers.  Audio is never
written by this module; probes are rendered in memory from the official clean
test clips.
"""
from __future__ import annotations

import hashlib
from fractions import Fraction

import numpy as np
from scipy.signal import resample_poly

from . import config


# ---------------------------------------------------------------------------
# Stable identifiers / RNG
# ---------------------------------------------------------------------------
def stable_digest(*parts: object) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update(str(p).encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()


def stable_seed(*parts: object) -> int:
    return int(stable_digest(*parts)[:16], 16)


def _peak_guard(y: np.ndarray, ceiling: float = config.MIX_PEAK_CEILING) -> np.ndarray:
    """Apply one global gain if and only if the signal would exceed the ceiling."""
    peak = float(np.max(np.abs(y))) if y.size else 0.0
    if peak > ceiling:
        y = y * (ceiling / peak)
    return y


def rms(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=np.float64)
    return float(np.sqrt(np.mean(x * x))) if x.size else 0.0


# ---------------------------------------------------------------------------
# Geometric probes
# ---------------------------------------------------------------------------
def semitone_fraction(semitones: float | int) -> Fraction:
    """Exact rational playback factor r approximating 2^(semitones/12)."""
    return Fraction(2.0 ** (float(semitones) / 12.0)).limit_denominator(
        config.RATE_RATIONAL_DENOMINATOR)


def semitone_ratio(semitones: float | int) -> float:
    return float(semitone_fraction(semitones))


def reverse_audio(x: np.ndarray) -> np.ndarray:
    """Time reversal Jx[n] = x[N-1-n]."""
    return np.ascontiguousarray(np.asarray(x)[::-1]).copy()


def rate_audio(x: np.ndarray, semitones: float | int) -> tuple[np.ndarray, float]:
    """Direct band-limited resampling = tape speed / pitch shift.

    For playback rate r > 0, the ideal output is y(t) = x(r t): every
    frequency and F0 is multiplied by r and duration is multiplied by 1/r.
    With x sampled at fs, y is x sampled at fs*r, relabelled to fs.  In
    scipy's resample_poly terms that is up/down = 1/r.

    Returns ``(y, r_actual)`` where r_actual is the rational factor used.
    """
    x = np.asarray(x)
    frac = semitone_fraction(semitones)            # r = p/q
    p, q = frac.numerator, frac.denominator
    # resample_poly(x, up, down) evaluates x at spacing down/(up fs).
    # We need spacing 1/(r fs) = q/(p fs), so up=q, down=p.
    y = resample_poly(x.astype(np.float64), q, p)
    y = _peak_guard(y)
    return np.ascontiguousarray(y, dtype=np.float32), p / q


def geometry_audio(x: np.ndarray, *, semitones: float | None,
                   reverse: bool) -> tuple[np.ndarray, float]:
    """Apply J if requested, then R_r.  R_r and J commute for centred J.

    Returns (y, r_actual); for r=1 this is exact reversal/copy.
    """
    y = np.asarray(x)
    if reverse:
        y = reverse_audio(y)
    if semitones is None or semitones == 0:
        return np.ascontiguousarray(y, dtype=np.float32), 1.0
    return rate_audio(y, semitones)


# ---------------------------------------------------------------------------
# Interference beds
# ---------------------------------------------------------------------------
def noise_bed(n: int, sr: int, kind: str, seed: int) -> np.ndarray:
    """Unit-RMS white or pink noise of exactly n samples.

    Pink noise is white Gaussian noise shaped in the frequency domain by
    1/sqrt(f) (power spectral density proportional to 1/f), DC removed.
    """
    rng = np.random.default_rng(seed)
    w = rng.standard_normal(n).astype(np.float64)
    if kind == "white":
        bed = w
    elif kind == "pink":
        spec = np.fft.rfft(w)
        f = np.fft.rfftfreq(n, 1.0 / sr)
        scale = np.zeros_like(f)
        nz = f > 0
        scale[nz] = 1.0 / np.sqrt(f[nz])
        spec *= scale
        spec[0] = 0.0
        bed = np.fft.irfft(spec, n=n)
    else:
        raise ValueError(f"unknown noise kind {kind!r}")
    bed -= bed.mean()
    r = rms(bed)
    if r == 0:
        raise RuntimeError("zero-RMS noise bed")
    return bed / r


def _tile_with_fade(donor: np.ndarray, n: int, offset: int) -> np.ndarray:
    """Cyclically tile a donor to n samples with equal-gain raised-cosine joins.

    Only used when no donor is at least as long as the target clip.
    """
    donor = np.asarray(donor, dtype=np.float64)
    L = len(donor)
    if L == 0:
        raise ValueError("empty donor")
    if offset:
        donor = np.roll(donor, -int(offset))
    if L >= n:
        return donor[:n].copy()
    fade = max(1, min(int(round(config.LOOP_FADE_S * config.SR)), L // 2))
    hop = L - fade
    out = np.zeros(n + L + fade, dtype=np.float64)
    ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(fade) / fade)
    pos = 0
    first = True
    while pos < n:
        seg = donor.copy()
        if not first:
            seg[:fade] *= ramp
        out[pos:pos + L] += seg
        pos += hop
        first = False
    return out[:n]


class DonorBank:
    """Lazy cache of official clean clips used as speech/music interference."""

    def __init__(self, manifest: dict, dataset_dir, loader):
        self.manifest = manifest
        self.dataset_dir = dataset_dir
        self._loader = loader
        self._records = manifest["clips"]
        self._cache: dict[str, np.ndarray] = {}

    def _audio(self, rec: dict) -> np.ndarray:
        key = rec["key"]
        if key not in self._cache:
            self._cache[key] = self._loader(self.dataset_dir, rec)
        return self._cache[key]

    def _choose(self, rng: np.random.Generator, candidates: list[dict]) -> dict:
        if not candidates:
            raise RuntimeError("empty donor candidate pool")
        return candidates[int(rng.integers(0, len(candidates)))]

    def _fit(self, rec: dict, n: int, rng: np.random.Generator) -> np.ndarray:
        x = self._audio(rec)
        if len(x) >= n:
            off = int(rng.integers(0, len(x) - n + 1))
            return np.asarray(x[off:off + n], dtype=np.float64)
        off = int(rng.integers(0, len(x)))
        return _tile_with_fade(x, n, off)

    def speech_donor(self, target: dict, n: int) -> np.ndarray:
        rng = np.random.default_rng(stable_seed("interference", "speech", target["key"]))
        base = [r for r in self._records if r["corpus"] in config.SPEECH_DONOR_CORPORA]
        cross = [r for r in base if r["corpus"] != target["corpus"]]
        pool = [r for r in cross if r["frames"] >= n]
        if not pool:
            pool = [r for r in cross if r is not target]
        if not pool:
            pool = [r for r in base if r["key"] != target["key"]]
        rec = self._choose(rng, pool)
        return self._fit(rec, n, rng)

    def music_bed(self, target: dict, n: int) -> np.ndarray:
        rng = np.random.default_rng(stable_seed("interference", "music", target["key"]))

        def pick(corpus: str) -> np.ndarray:
            allc = [r for r in self._records if r["corpus"] == corpus]
            allowed = [r for r in allc if r["key"] != target["key"]]
            long = [r for r in allowed if r["frames"] >= n]
            rec = self._choose(rng, long if long else allowed)
            return self._fit(rec, n, rng)

        a = pick(config.MUSIC_DONOR_A_CORPUS)
        b = pick(config.MUSIC_DONOR_B_CORPUS)
        a = a / max(rms(a), 1e-12)
        b = b / max(rms(b), 1e-12)
        bed = a + b
        return bed / max(rms(bed), 1e-12)


def interference_bed(kind: str, target: dict, x: np.ndarray, donor_bank: DonorBank,
                     sr: int = config.SR) -> np.ndarray:
    """Return unit-RMS interference bed aligned to target length."""
    n = len(x)
    if kind in ("white", "pink"):
        seed = stable_seed("interference", kind, target["key"])
        return noise_bed(n, sr, kind, seed)
    if kind == "speech":
        bed = donor_bank.speech_donor(target, n)
    elif kind == "music":
        bed = donor_bank.music_bed(target, n)
    else:
        raise ValueError(f"unknown interference type {kind!r}")
    r = rms(bed)
    if r == 0:
        raise RuntimeError("zero-RMS interference bed")
    return bed / r


def add_interference(x: np.ndarray, *, kind: str, tbr_db: float, target: dict,
                     donor_bank: DonorBank, sr: int = config.SR) -> np.ndarray:
    """Mix y = x + alpha*b so that 20log10(rms(x)/rms(alpha*b)) = tbr_db.

    TBR is defined over the whole clip support (not active-frame RMS).  The
    target is never modified except for one global peak-guard gain applied to
    the complete mixture if needed.
    """
    x64 = np.asarray(x, dtype=np.float64)
    bed = interference_bed(kind, target, x, donor_bank, sr)
    tx = rms(x64)
    if tx == 0:
        return np.asarray(x, dtype=np.float32)
    alpha = tx * (10.0 ** (-float(tbr_db) / 20.0))
    y = x64 + alpha * bed
    y = _peak_guard(y)
    return np.ascontiguousarray(y, dtype=np.float32)

