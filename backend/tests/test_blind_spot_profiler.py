"""Tests for the Cognitive Blind-Spot Profiler."""

from __future__ import annotations

from app.services.blind_spot_profiler import (
    TIME_PRESSURE_THRESHOLD_S,
    BlunderPattern,
    CognitiveProfile,
    _classify_eco_family,
    _classify_phase,
    build_profile,
)


# ──────────────────────────────────────────────────────────────────────────────
# Unit helpers
# ──────────────────────────────────────────────────────────────────────────────

def test_classify_phase_opening():
    assert _classify_phase(5) == "opening"
    assert _classify_phase(15) == "opening"


def test_classify_phase_middlegame():
    assert _classify_phase(16) == "middlegame"
    assert _classify_phase(35) == "middlegame"


def test_classify_phase_endgame():
    assert _classify_phase(36) == "endgame"
    assert _classify_phase(80) == "endgame"


def test_classify_eco_family_valid():
    assert _classify_eco_family("C45") == "C"
    assert _classify_eco_family("A10") == "A"
    assert _classify_eco_family("E60") == "E"


def test_classify_eco_family_none():
    assert _classify_eco_family(None) is None
    assert _classify_eco_family("") is None


# ──────────────────────────────────────────────────────────────────────────────
# Profile builder
# ──────────────────────────────────────────────────────────────────────────────

def _make_records(count: int, phase_move: int = 5, clock_s: float | None = None,
                  eco: str | None = None) -> list[dict]:
    return [
        {
            "move_number": phase_move,
            "fen_before": "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
            "eval_drop_centipawns": 150,
            "clock_remaining_s": clock_s,
            "eco": eco,
        }
        for _ in range(count)
    ]


def test_empty_blunders_returns_empty_profile():
    profile = build_profile("player-1", [])
    assert profile.total_blunders == 0
    assert profile.patterns == []
    assert profile.dominant_weakness is None


def test_profile_identifies_opening_phase():
    records = _make_records(10, phase_move=8)
    profile = build_profile("p1", records)
    assert profile.total_blunders == 10
    pattern_ids = [p.pattern_id for p in profile.patterns]
    assert "phase:opening" in pattern_ids


def test_profile_identifies_time_pressure():
    records = _make_records(6, clock_s=10.0)  # 10s < 45s threshold
    profile = build_profile("p1", records)
    time_patterns = [p for p in profile.patterns if p.pattern_id == "time_pressure"]
    assert len(time_patterns) == 1
    assert time_patterns[0].frequency == 6


def test_profile_no_time_pressure_when_above_threshold():
    records = _make_records(5, clock_s=120.0)  # 120s > 45s threshold
    profile = build_profile("p1", records)
    time_patterns = [p for p in profile.patterns if p.pattern_id == "time_pressure"]
    assert len(time_patterns) == 0


def test_profile_eco_pattern_detected():
    records = _make_records(8, eco="C45")
    profile = build_profile("p1", records)
    eco_patterns = [p for p in profile.patterns if "eco:C" in p.pattern_id]
    assert len(eco_patterns) == 1
    assert eco_patterns[0].frequency == 8


def test_patterns_sorted_by_frequency():
    """Dominant pattern should be the one with highest frequency."""
    opening_records = _make_records(10, phase_move=5)
    endgame_records = _make_records(3, phase_move=50)
    profile = build_profile("p1", opening_records + endgame_records)
    # First pattern should be the most frequent.
    assert profile.patterns[0].frequency >= profile.patterns[1].frequency
    assert profile.dominant_weakness == profile.patterns[0].label


def test_profile_returns_pct_of_total():
    records = _make_records(4, phase_move=8) + _make_records(6, phase_move=20)
    profile = build_profile("p1", records)
    total_pct = sum(p.pct_of_total for p in profile.patterns if "phase:" in p.pattern_id)
    # Phase percentages should sum to ~100%.
    assert 95.0 <= total_pct <= 105.0
