"""
MongoDB connection and index management module.

TECHNICAL: Singleton MongoClient wrapper connecting to document stores for rooms,
chat sessions, and security logs, initializing unique indices at startup.

PLAIN ENGLISH: Manages document database connections for live rooms, chat, and spectator sessions.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import os
from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "caissaminds")

_mongo_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """
    TECHNICAL: Returns a singleton MongoClient instance.
    PLAIN ENGLISH: Reuses one MongoDB connection across the application.
    """
    global _mongo_client
    if _mongo_client is None:
        _mongo_client = MongoClient(MONGODB_URL)
    return _mongo_client


def get_mongo_db() -> Database:
    """
    TECHNICAL: Returns handle to the configured MongoDB database.
    PLAIN ENGLISH: Gets the CaissaMinds database from MongoDB.
    """
    return get_mongo_client()[MONGODB_DB_NAME]


def init_mongo_indexes() -> None:
    """
    TECHNICAL: Builds indexes on rooms, chat_sessions, and telegram_sessions collections.
    PLAIN ENGLISH: Speeds up room and chat data searches in MongoDB.
    """
    db = get_mongo_db()
    db.rooms.create_index([("room_id", ASCENDING)], unique=True, name="idx_rooms_room_id")
    db.rooms.create_index([("host_user_id", ASCENDING)], name="idx_rooms_host_user_id")
    db.chat_sessions.create_index([("room_id", ASCENDING)], name="idx_chat_sessions_room_id")
    db.telegram_sessions.create_index([("user_id", ASCENDING)], name="idx_telegram_sessions_user_id")
