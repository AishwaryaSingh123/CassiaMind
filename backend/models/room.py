"""
Room Pydantic models for room management endpoints.

TECHNICAL: Defines Pydantic request and response schemas for creating, joining,
and updating room session settings.

PLAIN ENGLISH: Models game room creation, player joining, and host control settings.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RoomSettingsSchema(BaseModel):
    """Configuration options for a room session."""

    timeControl: str = "10+0"
    variant: str = "standard"
    isPrivate: bool = False


class SpectatorSchema(BaseModel):
    """Metadata for a room viewer."""

    userId: str
    username: str
    joinedAt: datetime


class RoomResponse(BaseModel):
    """Full room state returned to client."""

    model_config = ConfigDict(from_attributes=True)

    roomId: str
    code: str
    hostId: str
    guestId: str | None = None
    status: str = "waiting"
    settings: RoomSettingsSchema
    spectators: list[SpectatorSchema] = Field(default_factory=list)
    createdAt: datetime | str
    currentFen: str | None = None


class CreateRoomRequest(BaseModel):
    """Payload for creating a new room."""

    timeControl: str = "10+0"
    variant: str = "standard"
    colorPreference: str = "random"
    isPrivate: bool = False


class JoinRoomRequest(BaseModel):
    """Payload for joining an existing room."""

    code: str = Field(min_length=4, max_length=16)
    asSpectator: bool = False
