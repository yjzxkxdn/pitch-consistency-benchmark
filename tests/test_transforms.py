import numpy as np
import pytest

from pcb import config
from pcb import transforms as T


def _dominant_hz(y: np.ndarray, sr: int) -> float:
    # zero-padded FFT peak with quadratic interpolation on log magnitude
    y = np.asarray(y, dtype=np.float64)
    nfft = 1 << int(np.ceil(np.log2(len(y) * 8)))
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y)), n=nfft))
    k = int(np.argmax(spec))
    if 0 < k < len(spec) - 1:
        a, b, c = np.log(spec[k - 1] + 1e-30), np.log(spec[k] + 1e-30), np.log(spec[k + 1] + 1e-30)
        delta = 0.5 * (a - c) / (a - 2 * b + c)
    else:
        delta = 0.0
    return (k + delta) * sr / nfft


@pytest.mark.parametrize("s", [-4, -2, -1, 1, 2, 4])
def test_rate_scales_f0_and_duration(s):
    sr = 16000
    n = sr * 2
    t = np.arange(n) / sr
    x = (0.5 * np.sin(2 * np.pi * 220.0 * t)).astype(np.float32)
    y, r = T.rate_audio(x, s)
    nominal = 2.0 ** (s / 12.0)
    assert r == pytest.approx(nominal, rel=2e-4)
    assert len(y) == pytest.approx(len(x) / r, rel=2e-3)
    f = _dominant_hz(y, sr)
    assert f == pytest.approx(220.0 * r, abs=0.5)
    assert abs(1200 * np.log2(f / (220.0 * r))) < 0.05


def test_reverse_exact_and_reversed_rate_pitch_scaling():
    rng = np.random.default_rng(0)
    x = rng.normal(size=40000).astype(np.float32)
    j = T.reverse_audio(x)
    assert np.array_equal(j, x[::-1])
    assert np.array_equal(T.reverse_audio(j), x)
    sr = 16000
    t = np.arange(sr) / sr
    sine = (0.5 * np.sin(2 * np.pi * 180.0 * t)).astype(np.float32)
    rj, r = T.geometry_audio(sine, semitones=-2, reverse=True)
    assert len(rj) == pytest.approx(len(sine) / r, rel=2e-3)
    assert _dominant_hz(rj, sr) == pytest.approx(180.0 * r, abs=0.5)


def test_noise_beds_are_deterministic_unit_rms():
    for kind in ("white", "pink"):
        for seed in (0, 42):
            a = T.noise_bed(32000, 16000, kind, seed)
            b = T.noise_bed(32000, 16000, kind, seed)
            assert np.array_equal(a, b)
            assert abs(T.rms(a) - 1.0) < 1e-9
            assert abs(a.mean()) < 1e-9
        c = T.noise_bed(32000, 16000, kind, 1)
        assert not np.array_equal(a, c)


def test_interference_tbr_is_exactly_calibrated():
    sr = 16000
    rng = np.random.default_rng(3)
    n = sr * 2
    x = (0.1 * rng.normal(size=n)).astype(np.float32)
    # simple fake donor bank returning a unit-ish fixed bed
    class FakeBank:
        def speech_donor(self, target, n_):
            return np.sin(2 * np.pi * 130.0 * np.arange(n_) / sr) * 0.2

        def music_bed(self, target, n_):
            return rng.normal(size=n_)

    bank = FakeBank()
    target = {"key": "corpus/clip", "corpus": "KEELE", "frames": n}
    for kind in ("white", "pink", "speech", "music"):
        for tbr in (20, 10, 0, -5):
            y = T.add_interference(x, kind=kind, tbr_db=tbr, target=target, donor_bank=bank)
            assert np.max(np.abs(y)) <= config.MIX_PEAK_CEILING + 1e-6
            bed = y.astype(np.float64) - x.astype(np.float64)
            measured = 20 * np.log10(T.rms(x) / T.rms(bed))
            assert measured == pytest.approx(tbr, abs=0.02)


def test_semitone_fraction_accuracy():
    for s in config.RATE_SEMITONES:
        frac = T.semitone_fraction(s)
        nominal = 2.0 ** (s / 12.0)
        assert abs(1200 * np.log2(float(frac) / nominal)) < 0.1
