"""Frozen benchmark design constants (PCB v1.0.0).

Everything that can influence a score is listed here and is embedded as the
``design`` block of ``data/source_manifest.json`` by the manifest builder, so
a result can be tied to an exact protocol.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

VERSION = "1.2.0"

# ---------------------------------------------------------------------------
# Audio / scoring grid
# ---------------------------------------------------------------------------
SR = 16000
HOP = 256                    # 16 ms, identical to pitch-benchmark v2.1
GRID_S = HOP / SR
EDGE_GUARD_S = 0.10          # frames within 100 ms of either clip edge excluded
FMIN = 32.7                  # shared analysis pitch domain (Hz)
FMAX = 1200.0
# Union of the official corpus search ranges is 32.7-1200 Hz.  Classic
# trackers are configured with this fixed range; neural outputs are clipped
# to it.  Frames whose expected transported pitch leaves the domain are
# excluded from the rate-shift denominator and reported as range-excluded.

WITHIN_CENTS = (10, 25, 50, 100, 200)
PRIMARY_TOLERANCE_CENTS = 50
OCTAVE_BRACKET_CENTS = (1100, 1300)

# ---------------------------------------------------------------------------
# Geometric probes (exact label action on a baseline output)
# ---------------------------------------------------------------------------
RATE_SEMITONES = (-4, -2, -1, 1, 2, 4)
REVERSE = True
REVERSE_RATE_SEMITONES = (-2, 2)
RATE_RATIONAL_DENOMINATOR = 500   # rational approximation of 2^(s/12)

# ---------------------------------------------------------------------------
# Additive interference probes (baseline output is the consistency reference)
# ---------------------------------------------------------------------------
INTERFERENCE_TYPES = ("white", "pink", "speech", "music")
TBR_LEVELS_DB = (20, 10, 5, 0, -5)
INTERFERENCE_TYPE_LABELS = {
    "white": "White noise",
    "pink": "Pink noise",
    "speech": "Competing speech",
    "music": "Instrumental accompaniment",
}
SPEECH_DONOR_CORPORA = ("AVID", "APLAWD", "FDA", "KEELE", "OSFGlottis", "SVD")
MUSIC_DONOR_A_CORPUS = "Bach10Synth"
MUSIC_DONOR_B_CORPUS = "URMP"
NOISE_RMS_NORMALISED = True
MIX_PEAK_CEILING = 0.999
LOOP_FADE_S = 0.02

# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
N_BOOT = 20000
BOOT_SEED = 20261226
ALPHA = 0.05


@dataclass(frozen=True)
class Condition:
    id: str
    kind: str                    # "rate" | "reverse" | "reverse_rate" | "interference"
    label: str
    semitones: float | None = None
    reverse: bool = False
    interference_type: str | None = None
    tbr_db: float | None = None
    suite: str = "geometry"      # "geometry" | "interference"


def _semitone_id(s: int) -> str:
    return f"m{-s}" if s < 0 else f"p{s}"


def _condition_list() -> list[Condition]:
    out: list[Condition] = []
    for s in RATE_SEMITONES:
        out.append(Condition(f"rate_{_semitone_id(s)}", "rate",
                             f"rate {s:+d} st", semitones=float(s), suite="geometry"))
    if REVERSE:
        out.append(Condition("reverse", "reverse", "reversal", reverse=True,
                             suite="geometry"))
    for s in REVERSE_RATE_SEMITONES:
        out.append(Condition(f"reverse_rate_{_semitone_id(s)}", "reverse_rate",
                             f"reverse + {s:+d} st", semitones=float(s), reverse=True,
                             suite="geometry"))
    for typ in INTERFERENCE_TYPES:
        for tbr in TBR_LEVELS_DB:
            lev = f"m{-tbr}" if tbr < 0 else f"{tbr}"
            out.append(Condition(f"{typ}_{lev}", "interference",
                                 f"{INTERFERENCE_TYPE_LABELS[typ]} @ {tbr:+g} dB TBR",
                                 interference_type=typ, tbr_db=float(tbr),
                                 suite="interference"))
    return out


CONDITIONS: tuple[Condition, ...] = tuple(_condition_list())
CONTROL_ID = "clean"
ALL_CELL_IDS: tuple[str, ...] = (CONTROL_ID,) + tuple(c.id for c in CONDITIONS)
CONDITION_BY_ID = {c.id: c for c in CONDITIONS}

GEOMETRY_IDS = tuple(c.id for c in CONDITIONS if c.suite == "geometry")
RATE_IDS = tuple(c.id for c in CONDITIONS if c.kind == "rate")
REVERSE_IDS = tuple(c.id for c in CONDITIONS if c.kind == "reverse")
REVERSE_RATE_IDS = tuple(c.id for c in CONDITIONS if c.kind == "reverse_rate")
INTERFERENCE_IDS = tuple(c.id for c in CONDITIONS if c.suite == "interference")
NOISE_IDS = tuple(c.id for c in CONDITIONS if c.interference_type in ("white", "pink"))
SPEECH_IDS = tuple(c.id for c in CONDITIONS if c.interference_type == "speech")
MUSIC_IDS = tuple(c.id for c in CONDITIONS if c.interference_type == "music")

SUITES = {
    # "pcb" is the balanced co-headline: 0.5 * GEI + 0.5 * ISI (computed in
    # scoring.py, not a plain mean over the 29 conditions).
    "all_conditions": tuple(c.id for c in CONDITIONS),
    "gei": GEOMETRY_IDS,
    "rate": tuple(c.id for c in CONDITIONS if c.kind == "rate"),
    "reverse": REVERSE_IDS,
    "reverse_rate": REVERSE_RATE_IDS,
    "isi": INTERFERENCE_IDS,
    "noise": NOISE_IDS,
    "speech": SPEECH_IDS,
    "music": MUSIC_IDS,
}


def design_document() -> dict:
    return {
        "name": "Pitch Consistency Benchmark",
        "version": VERSION,
        "sr": SR,
        "hop": HOP,
        "grid_s": GRID_S,
        "edge_guard_s": EDGE_GUARD_S,
        "fmin_hz": FMIN,
        "fmax_hz": FMAX,
        "within_cents": list(WITHIN_CENTS),
        "primary_tolerance_cents": PRIMARY_TOLERANCE_CENTS,
        "octave_bracket_cents": list(OCTAVE_BRACKET_CENTS),
        "rate_semitones": list(RATE_SEMITONES),
        "reverse": REVERSE,
        "reverse_rate_semitones": list(REVERSE_RATE_SEMITONES),
        "rate_rational_denominator": RATE_RATIONAL_DENOMINATOR,
        "interference_types": list(INTERFERENCE_TYPES),
        "tbr_levels_db": list(TBR_LEVELS_DB),
        "speech_donor_corpora": list(SPEECH_DONOR_CORPORA),
        "music_donor_a_corpus": MUSIC_DONOR_A_CORPUS,
        "music_donor_b_corpus": MUSIC_DONOR_B_CORPUS,
        "loop_fade_s": LOOP_FADE_S,
        "n_boot": N_BOOT,
        "boot_seed": BOOT_SEED,
        "alpha": ALPHA,
        "suites": {k: list(v) for k, v in SUITES.items()},
        "conditions": [asdict(c) for c in CONDITIONS],
        "control_id": CONTROL_ID,
    }
