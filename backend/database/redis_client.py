"""
Redis in-memory cache client module.

TECHNICAL: Singleton Redis client manager providing low-latency cached state access
for live game positions, clock synchronization, and session states.

PLAIN ENGLISH: Manages fast in-memory caching to store live game moves and clock states.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import os

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
_redis_client = None


def get_redis_client():
    """
    TECHNICAL: Lazy-loads and returns a Redis client connection instance.
    PLAIN ENGLISH: Connects to Redis for fast temporary data storage.
    """
    global _redis_client
    if _redis_client is None:
        try:
            import redis
            _redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
        except ImportError:
            _redis_client = None
    return _redis_client
