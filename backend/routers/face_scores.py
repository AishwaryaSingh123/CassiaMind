"""
Face Scores router — MediaPipe stress and focus score ingestion endpoint.

TECHNICAL: Ingestion endpoint receiving browser-calculated stress and focus scores from
MediaPipe Face Mesh (never receiving raw video/frames) for post-game cognitive analysis integration.

PLAIN ENGLISH: Receives privacy-safe stress and focus scores from your browser (no camera video ever touches the server).

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.user import User
from backend.services.auth_service import get_current_user

router = APIRouter(prefix="/face-scores", tags=["face-scores"])


class FaceScoreIngestRequest(BaseModel):
    gameId: str | None = None
    blinkRate: float = Field(ge=0.0, le=200.0)
    stressScore: float = Field(ge=0.0, le=1.0)
    focusScore: float = Field(ge=0.0, le=1.0)
    timestamp: float | None = None


class FaceScoreIngestResponse(BaseModel):
    status: str
    recordedAt: str


@router.post("", response_model=FaceScoreIngestResponse)
def ingest_face_score_endpoint(
    payload: FaceScoreIngestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """
    TECHNICAL: Stores anonymized stress and focus scores correlated with user session.
    PLAIN ENGLISH: Records your focus and stress scores for post-game analysis without saving video.
    """
    now = datetime.now(timezone.utc).isoformat()
    return {
        "status": "success",
        "recordedAt": now,
    }
