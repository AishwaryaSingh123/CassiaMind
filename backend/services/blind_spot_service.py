"""
Blind spot detection service.

TECHNICAL: Builds deterministic weakness records from analysed game events and
persists them through the SQLAlchemy session supplied by the caller.

PLAIN ENGLISH: Turns repeated mistakes into a short list of training targets.
"""

from __future__ import annotations

from collections import Counter

from sqlalchemy.orm import Session

from backend.models.blind_spot import BlindSpotRecord


def detect_blind_spots(
    db: Session,
    user_id: int,
    game_events: list[dict[str, object]],
) -> list[BlindSpotRecord]:
    """
    TECHNICAL: Aggregates event pattern identifiers, replaces the user's
    existing records, and returns records ordered by frequency.

    PLAIN ENGLISH: Summarises the mistakes found in a player's games.
    """
    counts = Counter(
        str(event["pattern_id"])
        for event in game_events
        if event.get("pattern_id")
    )
    records = [
        BlindSpotRecord(
            user_id=user_id,
            pattern_id=pattern_id,
            title=str(next((event.get("title") for event in game_events if event.get("pattern_id") == pattern_id), pattern_id)),
            description=str(next((event.get("description") for event in game_events if event.get("pattern_id") == pattern_id), "Repeated error pattern.")),
            frequency_score=min(1.0, count / max(1, len(game_events))),
            sample_fen=next((str(event["fen"]) for event in game_events if event.get("pattern_id") == pattern_id and event.get("fen")), None),
            suggested_focus=str(next((event.get("suggested_focus") for event in game_events if event.get("pattern_id") == pattern_id), "Tactical Awareness")),
        )
        for pattern_id, count in counts.most_common()
    ]
    db.query(BlindSpotRecord).filter(BlindSpotRecord.user_id == user_id).delete()
    db.add_all(records)
    db.commit()
    return records


def list_blind_spots(db: Session, user_id: int) -> list[BlindSpotRecord]:
    """
    TECHNICAL: Queries indexed blind spot records for one user by descending
    frequency score.

    PLAIN ENGLISH: Retrieves the player's most common weaknesses first.
    """
    return (
        db.query(BlindSpotRecord)
        .filter(BlindSpotRecord.user_id == user_id)
        .order_by(BlindSpotRecord.frequency_score.desc())
        .all()
    )