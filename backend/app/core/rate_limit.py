"""Shared slowapi rate limiter instance for CaissaMinds.

Importing from ``app.core.rate_limit`` avoids circular imports between
``app.main`` (which registers the limiter) and route modules that reference it.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
