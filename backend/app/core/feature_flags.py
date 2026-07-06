"""Freemium feature-flag system for CaissaMinds.

Defines subscription tiers and FastAPI dependencies that gate access to premium
endpoints.  Free-tier users receive HTTP 403 Forbidden on premium routes.

Tiers
-----
- ``"free"``    — basic engine analysis, opening tree view
- ``"premium"`` — sparring bot, cognitive blind-spot profile, advanced RAG

Usage in route handlers::

    from app.core.feature_flags import require_tier

    @router.post("/move")
    async def get_sparring_move(
        ...,
        _: None = Depends(require_tier("premium")),
    ): ...
"""

from __future__ import annotations

from typing import Callable

from fastapi import Depends, HTTPException, status

from app.core.deps import get_optional_user
from app.models.pg.models import User

# Map feature names to the minimum tier required.
FEATURE_TIER_MAP: dict[str, str] = {
    "sparring_bot": "premium",
    "cognitive_profile": "premium",
    "advanced_rag": "premium",
    "basic_engine": "free",
    "opening_tree": "free",
}

# Tier hierarchy: higher index = higher access.
_TIER_ORDER: list[str] = ["free", "premium"]


def _tier_index(tier: str) -> int:
    """Return the numeric rank of a tier; unknown tiers rank lowest."""
    try:
        return _TIER_ORDER.index(tier)
    except ValueError:
        return 0


def require_tier(feature: str) -> Callable:
    """Return a FastAPI dependency that enforces the tier required for *feature*.

    Args:
        feature: Key in :data:`FEATURE_TIER_MAP`.  Raises ``ValueError`` when
                 the feature is not registered.

    Returns:
        An async FastAPI dependency function.  Raises HTTP 403 when the
        authenticated user's subscription tier is insufficient.
    """
    required_tier = FEATURE_TIER_MAP.get(feature)
    if required_tier is None:
        raise ValueError(f"Unknown feature flag: '{feature}'")

    async def _dependency(user: User = Depends(get_optional_user)) -> None:
        user_tier = getattr(user, "subscription_tier", "free")
        if _tier_index(user_tier) < _tier_index(required_tier):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Feature '{feature}' requires '{required_tier}' subscription. "
                    f"Current tier: '{user_tier}'."
                ),
            )

    return _dependency
