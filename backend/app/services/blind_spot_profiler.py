"""Cognitive Blind-Spot Profiler for CaissaMinds.

Analyses a player's historical blunder records and correlates them with three
metadata dimensions:

1. **Clock pressure** — blunders made with < 45 s remaining on the clock.
2. **Game phase** — opening (moves 1–15), middlegame (16–35), endgame (36+).
3. **Opening family** — ECO family letter (A / B / C / D / E).

The output is a ranked list of recurring failure patterns, each with a
frequency count and a human-readable description suitable for display in the
coaching UI and for feeding into Gemini Agent B narratives.
"""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)

# Time-pressure threshold in seconds (matches the engine_eval docstring).
TIME_PRESSURE_THRESHOLD_S: float = 45.0

# Phase boundaries in full-move numbers.
PHASE_OPENING_MAX_MOVE: int = 15
PHASE_MIDDLEGAME_MAX_MOVE: int = 35


def _classify_phase(move_number: int) -> str:
    """Return 'opening', 'middlegame', or 'endgame' for a full-move number."""
    if move_number <= PHASE_OPENING_MAX_MOVE:
        return "opening"
    if move_number <= PHASE_MIDDLEGAME_MAX_MOVE:
        return "middlegame"
    return "endgame"


def _classify_eco_family(eco: str | None) -> str | None:
    """Return the single-letter ECO family (A-E), or None when unavailable."""
    if eco and eco[0].upper() in "ABCDE":
        return eco[0].upper()
    return None


@dataclass
class BlunderPattern:
    """A detected recurring failure pattern with supporting evidence."""

    pattern_id: str
    label: str
    description: str
    frequency: int
    pct_of_total: float
    example_fens: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class CognitiveProfile:
    """Complete cognitive blind-spot profile for a single player."""

    player_id: str
    total_blunders: int
    patterns: list[BlunderPattern]
    dominant_weakness: str | None = None


def _build_patterns(
    blunder_records: list[dict[str, Any]],
    total: int,
) -> list[BlunderPattern]:
    """Derive BlunderPattern objects from raw blunder records.

    Each record must contain:
    - ``move_number``         (int)
    - ``fen_before``          (str)
    - ``eval_drop_centipawns``(int)
    - ``clock_remaining_s``   (float | None)
    - ``eco``                 (str | None)

    Returns patterns sorted descending by frequency.
    """
    phase_counter: Counter[str] = Counter()
    clock_count = 0
    eco_counter: Counter[str] = Counter()
    phase_fens: dict[str, list[str]] = {"opening": [], "middlegame": [], "endgame": []}

    for rec in blunder_records:
        move_num = rec.get("move_number", 1)
        phase = _classify_phase(move_num)
        phase_counter[phase] += 1
        phase_fens[phase].append(rec.get("fen_before", ""))

        clock_s = rec.get("clock_remaining_s")
        if clock_s is not None and clock_s < TIME_PRESSURE_THRESHOLD_S:
            clock_count += 1

        family = _classify_eco_family(rec.get("eco"))
        if family:
            eco_counter[family] += 1

    patterns: list[BlunderPattern] = []

    # --- Phase patterns ---
    for phase, count in phase_counter.most_common():
        pct = round(count / total * 100, 1) if total else 0.0
        patterns.append(
            BlunderPattern(
                pattern_id=f"phase:{phase}",
                label=f"{phase.capitalize()} blunders",
                description=(
                    f"You blunder most frequently during the {phase} "
                    f"({count} of {total} total, {pct}%). "
                    f"Focus practice drills on this phase."
                ),
                frequency=count,
                pct_of_total=pct,
                example_fens=phase_fens[phase][:3],
            )
        )

    # --- Time-pressure pattern ---
    if clock_count:
        pct = round(clock_count / total * 100, 1) if total else 0.0
        patterns.append(
            BlunderPattern(
                pattern_id="time_pressure",
                label="Time-pressure blunders",
                description=(
                    f"{clock_count} of your blunders ({pct}%) occurred with "
                    f"fewer than {int(TIME_PRESSURE_THRESHOLD_S)} seconds remaining. "
                    "Practice faster pattern recognition under clock pressure."
                ),
                frequency=clock_count,
                pct_of_total=pct,
                metadata={"threshold_s": TIME_PRESSURE_THRESHOLD_S},
            )
        )

    # --- ECO family patterns ---
    for family, count in eco_counter.most_common(3):
        pct = round(count / total * 100, 1) if total else 0.0
        patterns.append(
            BlunderPattern(
                pattern_id=f"eco:{family}",
                label=f"ECO family {family} blunders",
                description=(
                    f"You blunder {count} times ({pct}%) in ECO family {family} openings. "
                    "Consider deeper preparation or avoiding this opening family."
                ),
                frequency=count,
                pct_of_total=pct,
                metadata={"eco_family": family},
            )
        )

    patterns.sort(key=lambda p: p.frequency, reverse=True)
    return patterns


def build_profile(
    player_id: str, blunder_records: list[dict[str, Any]]
) -> CognitiveProfile:
    """Build a :class:`CognitiveProfile` from a list of blunder records.

    Args:
        player_id:       The player's UUID string.
        blunder_records: Raw blunder dicts from the database (see _build_patterns
                         for required fields).

    Returns:
        A ranked profile; ``dominant_weakness`` is the highest-frequency pattern.
    """
    total = len(blunder_records)
    if total == 0:
        logger.info("build_profile: no blunders for player %s.", player_id)
        return CognitiveProfile(player_id=player_id, total_blunders=0, patterns=[])

    patterns = _build_patterns(blunder_records, total)
    dominant = patterns[0].label if patterns else None

    logger.info(
        "build_profile: player=%s total=%d patterns=%d dominant=%s",
        player_id,
        total,
        len(patterns),
        dominant,
    )
    return CognitiveProfile(
        player_id=player_id,
        total_blunders=total,
        patterns=patterns,
        dominant_weakness=dominant,
    )
