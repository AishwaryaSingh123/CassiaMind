"""Tests for the freemium feature-flag system.

Verifies that:
- Free-tier users cannot access premium routes (HTTP 403).
- Premium-tier users can access premium routes.
- Unknown feature names raise ValueError.
- The FEATURE_TIER_MAP is correctly structured.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.feature_flags import (
    FEATURE_TIER_MAP,
    _tier_index,
    require_tier,
)


# ──────────────────────────────────────────────────────────────────────────────
# Tier helper
# ──────────────────────────────────────────────────────────────────────────────

def test_tier_index_free_lower_than_premium():
    assert _tier_index("free") < _tier_index("premium")


def test_tier_index_unknown_returns_zero():
    assert _tier_index("enterprise") == 0


# ──────────────────────────────────────────────────────────────────────────────
# FEATURE_TIER_MAP structure
# ──────────────────────────────────────────────────────────────────────────────

def test_feature_tier_map_contains_required_features():
    required = {"sparring_bot", "cognitive_profile", "advanced_rag", "basic_engine", "opening_tree"}
    assert required.issubset(FEATURE_TIER_MAP.keys())


def test_sparring_bot_requires_premium():
    assert FEATURE_TIER_MAP["sparring_bot"] == "premium"


def test_cognitive_profile_requires_premium():
    assert FEATURE_TIER_MAP["cognitive_profile"] == "premium"


def test_basic_engine_is_free():
    assert FEATURE_TIER_MAP["basic_engine"] == "free"


# ──────────────────────────────────────────────────────────────────────────────
# require_tier dependency
# ──────────────────────────────────────────────────────────────────────────────

def test_require_tier_unknown_feature_raises():
    with pytest.raises(ValueError, match="Unknown feature flag"):
        require_tier("nonexistent_feature")


@pytest.mark.asyncio
async def test_require_tier_free_user_denied_premium():
    """A free-tier user must receive HTTP 403 on premium features."""
    from fastapi import HTTPException

    free_user = MagicMock()
    free_user.subscription_tier = "free"

    dependency_fn = require_tier("sparring_bot")
    # Extract the inner async function from the returned dependency.
    with pytest.raises(HTTPException) as exc_info:
        await dependency_fn(user=free_user)
    assert exc_info.value.status_code == 403
    assert "premium" in exc_info.value.detail


@pytest.mark.asyncio
async def test_require_tier_premium_user_allowed():
    """A premium-tier user must not be blocked."""
    premium_user = MagicMock()
    premium_user.subscription_tier = "premium"

    dependency_fn = require_tier("sparring_bot")
    # Should complete without raising.
    result = await dependency_fn(user=premium_user)
    assert result is None


@pytest.mark.asyncio
async def test_require_tier_free_user_allowed_on_free_feature():
    """A free-tier user must be allowed on free-tier features."""
    free_user = MagicMock()
    free_user.subscription_tier = "free"

    dependency_fn = require_tier("basic_engine")
    result = await dependency_fn(user=free_user)
    assert result is None
