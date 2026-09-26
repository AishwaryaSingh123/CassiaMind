"""
Room state service.

TECHNICAL: Provides process-local room creation, lookup, joining, and leaving
operations using the project's Pydantic room schemas.

PLAIN ENGLISH: Keeps track of open game rooms while the server is running.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from backend.models.room import RoomResponse, RoomSettingsSchema


_rooms: dict[str, RoomResponse] = {}


def create_room(
    host_id: str,
    time_control: str = "10+0",
    variant: str = "standard",
    is_private: bool = False,
) -> RoomResponse:
    """
    TECHNICAL: Creates a unique room identifier and code, stores the room,
    and returns its response schema.

    PLAIN ENGLISH: Opens a new room that another player can join.
    """
    room_id = str(uuid4())
    room = RoomResponse(
        roomId=room_id,
        code=uuid4().hex[:8].upper(),
        hostId=host_id,
        settings=RoomSettingsSchema(
            timeControl=time_control,
            variant=variant,
            isPrivate=is_private,
        ),
        createdAt=datetime.now(timezone.utc),
    )
    _rooms[room_id] = room
    return room


def find_room(code: str) -> RoomResponse | None:
    """
    TECHNICAL: Performs a case-insensitive lookup over active room codes.

    PLAIN ENGLISH: Finds an open room from the code a player entered.
    """
    normalized_code = code.strip().upper()
    return next((room for room in _rooms.values() if room.code == normalized_code), None)


def join_room(code: str, guest_id: str) -> RoomResponse:
    """
    TECHNICAL: Assigns a guest to a waiting room and marks it active; rejects
    missing or already occupied rooms with ValueError.

    PLAIN ENGLISH: Adds a player to an available room.
    """
    room = find_room(code)
    if room is None:
        raise ValueError("Room was not found")
    if room.guestId is not None:
        raise ValueError("Room already has two players")
    room.guestId = guest_id
    room.status = "active"
    return room


def leave_room(room_id: str, user_id: str) -> RoomResponse | None:
    """
    TECHNICAL: Removes a guest or deletes a room when its host leaves.

    PLAIN ENGLISH: Lets a player leave and closes host-owned rooms.
    """
    room = _rooms.get(room_id)
    if room is None:
        return None
    if room.hostId == user_id:
        return _rooms.pop(room_id)
    if room.guestId == user_id:
        room.guestId = None
        room.status = "waiting"
    return room