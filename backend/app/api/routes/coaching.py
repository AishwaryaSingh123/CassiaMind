from typing import Any
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select

from app.core.auth import get_current_user
from app.core.database import get_db, AsyncSession
from app.models.pg.models import CoachingProfile, User

router = APIRouter(tags=["coaching"])

@router.get("/coaching/profile")
async def get_coaching_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Get the user's AI coaching profile."""
    profile = await db.scalar(select(CoachingProfile).where(CoachingProfile.user_id == user.id))
    
    if not profile:
        # Create a default profile if they don't have one
        profile = CoachingProfile(
            user_id=user.id,
            archetype="Unknown",
            strengths=[],
            weaknesses=[],
            recommended_focus="Play more games to generate an AI coaching profile."
        )
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
        
    return {
        "archetype": profile.archetype,
        "strengths": profile.strengths,
        "weaknesses": profile.weaknesses,
        "recommended_focus": profile.recommended_focus,
        "last_updated_at": profile.last_updated_at.isoformat() if profile.last_updated_at else None,
    }
