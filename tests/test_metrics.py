import numpy as np
import pytest

from pcb import config
from pcb.metrics import PitchTrack, canonical_times, derive_rates, evaluate_pair, sample_track
from pcb import transforms as T


def _track(fn_hz, n_frames, voiced_fn=None):
    t = canonical_times(n_frames)
    f = np.asarray(fn_hz(t), dtype=np.float64)
    v = (f > 0) if voiced_fn is None else (np.asarray(voiced_fn(t), dtype=bool) & (f > 0))
    f = np.where(v, f, 0.0)
    return PitchTrack(f, v)


def test_sample_track_interpolation_and_voicing():
    f = np.array([100.0, 200.0, 0.0, 400.0])
    v = f > 0
    q = np.array([0.0, 0.008, 0.016, 0.020, 0.024, 0.048, 0.10])
    got, gv = sample_track(f, v, q)
    assert gv.tolist() == [True, True, True, True, True, True, True]
    assert got[1] == pytest.approx(np.sqrt(100 * 200))
    assert got[2] == pytest.approx(200.0)
    # between voiced and unvoiced nearest wins
    assert got[3] == pytest.approx(200.0)
    assert got[4] == pytest.approx(200.0)   # exact tie -> left/nearest voiced
    assert got[5] == pytest.approx(400.0)
    assert got[6] == pytest.approx(400.0)   # extrapolation to the last voiced frame


def _identity_semantics(rate, reverse, n):
    t = np.arange(n) / config.SR
    return t


@pytest.mark.parametrize("s", [-4, -2, 1, 2, 4])
def test_rate_equivariant_tracker_has_zero_residual(s):
    sr = config.SR
    n = sr * 3
    n_out = n // config.HOP
    # analytic smooth trajectory with vibrato and voiced/unvoiced regions
    def f_of_time(t):
        t = np.asarray(t)
        f = 180.0 * 2.0 ** (0.4 * np.sin(2 * np.pi * 0.7 * t) / 12.0) * 2.0 ** (0.3 * t / 3.0)
        gate = (t > 0.15) & (t < 2.8)
        return np.where(gate, f, 0.0)

    frac = T.semitone_fraction(s)
    r = frac.numerator / frac.denominator
    # output duration T/r, canonical augmented grid times
    n_out_aug = int(np.floor((n / r) / config.HOP))
    # construct augmented track analytically from the same physical law:
    # frequency at transformed time tau is r * f_orig(r * tau)
    ta = canonical_times(n_out_aug)
    fa = r * f_of_time(r * ta)
    # clip/safety like tracker
    fa = np.clip(fa, config.FMIN, config.FMAX)
    va = fa > 0
    base = _track(f_of_time, n_out)
    aug = PitchTrack(fa, va)
    stats = evaluate_pair(base.pitch, base.voiced, aug.pitch, aug.voiced, n,
                          rate=r, reverse=False)
    assert stats["n_ref"] > 150
    assert stats["n_both"] == stats["n_ref"]
    # The hard voiced/unvoiced gate is discontinuous by one augmented frame
    # at each boundary; away from those two frames the analytic residual is
    # zero up to grid interpolation.
    assert stats["n_within_10"] >= stats["n_ref"] - 4
    assert stats["median_abs_cents"] is not None
    assert stats["median_abs_cents"] < 0.5


def test_reversal_equivariant_tracker_has_zero_residual():
    n = config.SR * 2
    n_out = n // config.HOP
    T_total = n / config.SR
    T_rev = (n - 1) / config.SR

    def f_orig(t):
        t = np.asarray(t)
        return np.where((t > 0.2) & (t < 1.8),
                        220.0 + 30.0 * np.sin(2 * np.pi * 1.1 * t), 0.0)

    base = _track(f_orig, n_out)
    ta = canonical_times(n_out)
    # reversed output at time tau is baseline physical track at T_rev - tau
    fa = f_orig(T_rev - ta)
    aug = PitchTrack(fa, fa > 0)
    stats = evaluate_pair(base.pitch, base.voiced, aug.pitch, aug.voiced, n,
                          rate=1.0, reverse=True)
    assert stats["n_ref"] > 90
    assert stats["n_both"] == stats["n_ref"]
    assert stats["n_within_10"] == stats["n_ref"]
    assert abs(stats["mean_signed_cents"]) < 1e-2


def test_metric_counts_dropout_false_activation_and_quantiles():
    n = config.SR * 2
    n_out = n // config.HOP
    t = canonical_times(n_out)
    base_f = np.where((t > 0.3) & (t < 1.7), 200.0, 0.0)
    base = PitchTrack(base_f, base_f > 0)
    # make some voiced frames wrong octave, some dropped, some false positives
    aug_f = base_f.copy()
    aug_v = base.voiced.copy()
    voiced_idx = np.flatnonzero(base.voiced)
    wrong = voiced_idx[10:20]
    aug_f[wrong] = 400.0
    drop = voiced_idx[20:30]
    aug_v[drop] = False
    aug_f[drop] = 0.0
    unv_idx = np.flatnonzero((~base.voiced) & (t >= 0.12) & (t <= 1.9))
    aug_v[unv_idx[0:5]] = True
    aug_f[unv_idx[0:5]] = 200.0
    stats = evaluate_pair(base.pitch, base.voiced, aug_f, aug_v, n)
    nref = stats["n_ref"]
    assert stats["n_both"] == nref - 10
    assert stats["n_dropout"] == 10
    assert stats["n_false_activation"] == 5
    assert stats["n_octave_up"] == 10
    assert stats["n_within_50"] == nref - 20
    r = derive_rates(stats)
    assert r["conditional_50_pct"] == pytest.approx(100.0 * (nref - 20) / (nref - 10))
    assert r["voiced_retention_pct"] == pytest.approx(100.0 * (nref - 10) / nref)
    assert stats["median_abs_cents"] == 0.0
    assert stats["p95_abs_cents"] == pytest.approx(1200.0)


def test_clean_identity_is_perfect_and_edge_guard_excludes_short_clip():
    n = config.SR
    n_out = n // config.HOP
    base = _track(lambda t: np.where((t > 0.1) & (t < 0.9), 150.0 + 20 * t, 0.0), n_out)
    stats = evaluate_pair(base.pitch, base.voiced, base.pitch, base.voiced, n)
    r = derive_rates(stats)
    assert r["e2e_50_pct"] == 100.0
    assert r["voicing_agreement_pct"] == 100.0
    assert r["voiced_retention_pct"] == 100.0
    assert stats["n_ref"] > 0


def test_constant_wrong_pitch_is_equivalent_under_reversal_but_wrong_offset_track_is_not():
    # A constant tracker passes reversal consistency only; rate shifts expose it.
    n = config.SR
    n_out = n // config.HOP
    base = PitchTrack(np.full(n_out, 200.0), np.ones(n_out, dtype=bool))
    aug = PitchTrack(np.full(n_out, 200.0), np.ones(n_out, dtype=bool))
    s_rev = evaluate_pair(base.pitch, base.voiced, aug.pitch, aug.voiced, n, reverse=True)
    assert derive_rates(s_rev)["e2e_50_pct"] == 100.0
    s_rate = evaluate_pair(base.pitch, base.voiced, aug.pitch, aug.voiced, n, rate=2.0)
    assert derive_rates(s_rate)["e2e_50_pct"] == 0.0


def test_all_unvoiced_is_flagged_by_zero_ref_denominator():
    n = config.SR
    n_out = n // config.HOP
    empty = np.zeros(n_out)
    stats = evaluate_pair(empty, np.zeros(n_out, dtype=bool), empty, np.zeros(n_out, dtype=bool), n)
    assert stats["n_ref"] == 0
    assert derive_rates(stats)["e2e_50_pct"] is None
