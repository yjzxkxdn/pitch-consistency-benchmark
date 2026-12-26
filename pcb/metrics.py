"""Paired consistency metrics between a baseline and a transformed run.

No reference annotation is read here.  For geometric probes the expected
trajectory is the tracker's own clean output transported analytically; for
interference probes it is the tracker's own clean output at the same time.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from . import config


@dataclass
class PitchTrack:
    """Canonical-grid tracker output (time stamps are implicit: j * GRID_S)."""
    pitch: np.ndarray       # float64 Hz, 0 where unvoiced
    voiced: np.ndarray      # bool


def canonical_times(n: int) -> np.ndarray:
    return np.arange(n, dtype=np.float64) * config.GRID_S


def sample_track(pitch: np.ndarray, voiced: np.ndarray,
                 queries: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate a canonical-grid track at arbitrary query times.

    Mirrors the official pitch-benchmark resampling rule: between two voiced
    neighbours pitch is linearly interpolated in log-frequency (cents); if
    either neighbour is unvoiced the nearest frame is used if it is voiced;
    otherwise the query is unvoiced.
    """
    pitch = np.asarray(pitch, dtype=np.float64)
    voiced = np.asarray(voiced, dtype=bool)
    q = np.asarray(queries, dtype=np.float64)
    n = len(pitch)
    if n == 0:
        return np.zeros_like(q), np.zeros_like(q, dtype=bool)
    if n == 1:
        out = np.where(voiced[0], pitch[0], 0.0)
        return out.copy(), np.full(q.shape, bool(voiced[0]), dtype=bool)
    times = canonical_times(n)
    right = np.searchsorted(times, q, side="left")
    right = np.clip(right, 1, n - 1)
    left = right - 1
    near = np.where(np.abs(times[right] - q) < np.abs(q - times[left]), right, left)
    v_left = voiced[left]
    v_right = voiced[right]
    inside = v_left & v_right
    span = times[right] - times[left]
    w = np.clip((q - times[left]) / span, 0.0, 1.0)
    safe_left = np.where(v_left, pitch[left], 1.0)
    safe_right = np.where(v_right, pitch[right], 1.0)
    log_left = np.log2(np.maximum(safe_left, 1e-12))
    log_right = np.log2(np.maximum(safe_right, 1e-12))
    interp = np.exp2(log_left + w * (log_right - log_left))
    near_voiced = voiced[near]
    out_pitch = np.where(near_voiced,
                         np.where(inside, interp, np.where(voiced[near], pitch[near], 0.0)),
                         0.0)
    return out_pitch.astype(np.float64), near_voiced.copy()


def _quantile(values: np.ndarray, q: float) -> float | None:
    if values.size == 0:
        return None
    return float(np.percentile(values, q))


def evaluate_pair(base_pitch: np.ndarray, base_voiced: np.ndarray,
                  aug_pitch: np.ndarray, aug_voiced: np.ndarray,
                  n_samples: int, *, rate: float = 1.0, reverse: bool = False,
                  sr: int = config.SR,
                  edge_guard_s: float = config.EDGE_GUARD_S,
                  fmin: float = config.FMIN, fmax: float = config.FMAX) -> dict:
    """Compute per-clip paired consistency sufficient statistics.

    ``base_*`` is the clean extraction on the original clip of ``n_samples``
    samples. ``aug_*`` is the extraction on the probe at its own native output
    grid (implicit 16 ms stamps).  ``rate`` is the exact rational playback
    factor applied after optional reversal.

    The paired analysis is performed on the original clean frame times t:
      augmented output is queried at  t / rate
      baseline expected output at     t            (forward)
                                   or T_rev - t    (reversed)
      expected pitch = rate * baseline pitch.
    """
    base_pitch = np.asarray(base_pitch, dtype=np.float64)
    base_voiced = np.asarray(base_voiced, dtype=bool)
    aug_pitch = np.asarray(aug_pitch, dtype=np.float64)
    aug_voiced = np.asarray(aug_voiced, dtype=bool)
    n = int(n_samples)
    T = n / float(sr)
    t_rev = (n - 1) / float(sr)
    t = canonical_times(len(base_pitch))
    valid = (t >= edge_guard_s - 1e-12) & (t <= T - edge_guard_s + 1e-12)

    base_query = (t_rev - t) if reverse else t
    ref_pitch, ref_voiced = sample_track(base_pitch, base_voiced, base_query)
    aug_query = t / float(rate)
    got_pitch, got_voiced = sample_track(aug_pitch, aug_voiced, aug_query)

    if not np.isfinite(ref_pitch).all() or not np.isfinite(got_pitch).all():
        raise ValueError("non-finite pitch in paired evaluation")

    raw_voiced = valid & ref_voiced
    expected = float(rate) * ref_pitch
    in_domain = ref_voiced & (expected >= fmin) & (expected <= fmax)
    ref_mask = valid & in_domain
    unvoiced_mask = valid & ~ref_voiced

    n_frames = int(valid.sum())
    n_ref = int(ref_mask.sum())
    n_base_voiced_raw = int(raw_voiced.sum())
    n_range_excluded = n_base_voiced_raw - n_ref
    n_unvoiced = int(unvoiced_mask.sum())
    got_v = got_voiced & ref_mask
    n_both = int(got_v.sum())
    n_dropout = n_ref - n_both
    n_false_activation = int((got_voiced & unvoiced_mask).sum())
    n_unvoiced_kept = n_unvoiced - n_false_activation

    result = {
        "n_frames": n_frames,
        "n_base_voiced_raw": n_base_voiced_raw,
        "n_range_excluded": int(n_range_excluded),
        "n_ref": n_ref,
        "n_unvoiced": n_unvoiced,
        "n_scored": n_ref + n_unvoiced,
        "n_both": n_both,
        "n_dropout": int(n_dropout),
        "n_false_activation": n_false_activation,
        "n_unvoiced_kept": int(n_unvoiced_kept),
        "n_octave_up": 0,
        "n_octave_down": 0,
        "sum_abs_cents": 0.0,
        "sum_signed_cents": 0.0,
        "median_abs_cents": None,
        "p90_abs_cents": None,
        "p95_abs_cents": None,
        "mean_abs_cents": None,
        "mean_signed_cents": None,
    }
    for c in config.WITHIN_CENTS:
        result[f"n_within_{c}"] = 0

    if n_both > 0:
        fa = got_pitch[got_v]
        exp = expected[got_v]
        if np.any(fa <= 0):
            raise ValueError("voiced augmented pitch must be positive")
        signed = 1200.0 * np.log2(fa / exp)
        signed = signed[np.isfinite(signed)]
        if len(signed) != n_both:
            # non-finite residual counts as non-hit but stays in n_both
            detailed_n = len(signed)
        else:
            detailed_n = n_both
        abs_c = np.abs(signed)
        lo, hi = config.OCTAVE_BRACKET_CENTS
        result["n_octave_up"] = int(np.sum((signed >= lo) & (signed <= hi)))
        result["n_octave_down"] = int(np.sum((signed <= -lo) & (signed >= -hi)))
        for c in config.WITHIN_CENTS:
            result[f"n_within_{c}"] = int(np.sum(abs_c < c))
        result["sum_abs_cents"] = float(abs_c.sum())
        result["sum_signed_cents"] = float(signed.sum())
        if detailed_n > 0:
            result["median_abs_cents"] = _quantile(abs_c, 50)
            result["p90_abs_cents"] = _quantile(abs_c, 90)
            result["p95_abs_cents"] = _quantile(abs_c, 95)
            result["mean_abs_cents"] = float(abs_c.mean())
            result["mean_signed_cents"] = float(signed.mean())
    return result


def derive_rates(stats: dict) -> dict:
    """Turn counts into the named rates (percentages) used in reports."""
    def pct(num: int, den: int) -> float | None:
        return 100.0 * float(num) / float(den) if den > 0 else None

    n_ref = int(stats["n_ref"])
    n_both = int(stats["n_both"])
    n_unv = int(stats["n_unvoiced"])
    n_scored = int(stats["n_scored"])
    n_50 = int(stats.get("n_within_50", 0))
    out = {
        "e2e_50_pct": pct(n_50, n_ref),
        "conditional_50_pct": pct(n_50, n_both),
        "voiced_retention_pct": pct(n_both, n_ref),
        "voiced_dropout_pct": pct(int(stats["n_dropout"]), n_ref),
        "conditional_10_pct": pct(int(stats.get("n_within_10", 0)), n_both),
        "conditional_25_pct": pct(int(stats.get("n_within_25", 0)), n_both),
        "conditional_100_pct": pct(int(stats.get("n_within_100", 0)), n_both),
        "conditional_200_pct": pct(int(stats.get("n_within_200", 0)), n_both),
        "octave_up_pct": pct(int(stats.get("n_octave_up", 0)), n_both),
        "octave_down_pct": pct(int(stats.get("n_octave_down", 0)), n_both),
        "unvoiced_retention_pct": pct(int(stats["n_unvoiced_kept"]), n_unv),
        "false_activation_pct": pct(int(stats["n_false_activation"]), n_unv),
        "voicing_agreement_pct": pct(int(stats["n_both"]) + int(stats["n_unvoiced_kept"]),
                                      n_scored),
        "median_abs_cents": stats.get("median_abs_cents"),
        "p90_abs_cents": stats.get("p90_abs_cents"),
        "p95_abs_cents": stats.get("p95_abs_cents"),
        "mean_abs_cents": stats.get("mean_abs_cents"),
        "mean_signed_cents": stats.get("mean_signed_cents"),
        "n_range_excluded_pct_of_voiced": pct(int(stats["n_range_excluded"]),
                                              int(stats["n_base_voiced_raw"])),
    }
    return out

