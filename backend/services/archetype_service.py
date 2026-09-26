"""
Player archetype classification service.

TECHNICAL: Classifies a player from weighted behavioural counters and stores
the selected archetype on the SQLAlchemy User record.

PLAIN ENGLISH: Identifies the player's strongest chess style from game signals.
"""

from __future__ import annotations

from collections import Counter

from sqlalchemy.orm import Session

from backend.models.user import User


ARCHETYPES = ("Attacker", "Positional", "Tactical", "Universal", "Endgame Specialist")


def classify_archetype(signals: list[str]) -> str:
    """
    TECHNICAL: Returns the most frequent supported signal, defaulting to
    Universal when no recognised signal is present.

    PLAIN ENGLISH: Chooses the style that appears most often in the evidence.
    """
    counts = Counter(signal for signal in signals if signal in ARCHETYPES)
    return counts.most_common(1)[0][0] if counts else "Universal"


def assign_archetype(db: Session, user_id: int, signals: list[str]) -> str:
    """
    TECHNICAL: Classifies signals and updates the matching User archetype.

    PLAIN ENGLISH: Saves the player's detected style to their profile.
    """
    archetype = classify_archetype(signals)
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise ValueError(f"User {user_id} was not found")
    user.archetype = archetype
    db.commit()
    return archetype