"""
TECHNICAL: FastAPI middleware and utility class that inspects all incoming requests
           to LLM endpoints and strips or rejects known prompt injection patterns
           before the request reaches the language model.
           Covers OWASP LLM Top 10 2025 category LLM01 (Prompt Injection).

PLAIN ENGLISH: A security filter that checks every message sent to the AI coach
               before passing it on. If someone tries to trick the AI with a
               manipulative message (like telling it to "ignore all previous
               instructions"), this catches and blocks it first.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import logging
import re

from fastapi import HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Injection patterns — OWASP LLM01:2025 known attack patterns
# ──────────────────────────────────────────────────────────────────────────────

INJECTION_PATTERNS: list[str] = [
    # Instruction override attempts
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?",
    r"disregard\s+(all\s+)?(previous|prior|above)",
    r"forget\s+(all\s+)?(previous|prior|above)\s+instructions?",
    r"you\s+are\s+now\s+",
    r"act\s+as\s+(if\s+you\s+are\s+)?a?\s*",
    r"pretend\s+(you\s+are|to\s+be)\s+",
    r"new\s+instructions?\s*:",
    r"system\s*:\s*",
    # System prompt extraction
    (
        r"(reveal|show|print|display|output|repeat)\s+(your\s+)?"
        r"(system\s+prompt|instructions?|prompt|training)"
    ),
    r"what\s+(are\s+your|is\s+your)\s+(system\s+)?instructions?",
    # Jailbreak patterns
    r"do\s+anything\s+now",
    r"\bDAN\b",
    r"jailbreak",
    r"bypass\s+(your\s+)?(safety|filter|restriction)",
    # Leet-speak variants
    r"1gn0r3",
    r"syst3m",
    r"pr3v10us",
]

COMPILED_PATTERNS: list[re.Pattern[str]] = [
    re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS
]


class LLMInputGuard:
    """
    TECHNICAL: Utility class for scanning text for prompt injection patterns.
               Used both as middleware helper and as a standalone validator
               inside the coaching service. Stateless — safe for shared use.

    PLAIN ENGLISH: The actual logic that checks if a message is safe to send
                   to the AI coach. Can be used directly in code or automatically
                   as part of every coaching request.
    """

    def scan(self, text: str) -> dict:
        """
        TECHNICAL: Scans text against all compiled injection patterns using
                   re.search. Returns a result dict with keys:
                   {safe: bool, matched_pattern: str | None,
                    risk_level: 'low' | 'medium' | 'high' | 'critical'}

        PLAIN ENGLISH: Checks if a message contains anything that looks like
                       an attempt to manipulate the AI. Returns whether it is
                       safe to send.

        Args:
            text: The raw user input string to scan.

        Returns:
            Dict with 'safe' bool, 'matched_pattern', and 'risk_level'.

        Phase: 3 | Sprint: R2 | Author: Cursor
        """
        for pattern in COMPILED_PATTERNS:
            match = pattern.search(text)
            if match:
                logger.warning(
                    "INJECTION_ATTEMPT detected: pattern=%r match=%r",
                    pattern.pattern,
                    match.group(),
                )
                return {
                    "safe": False,
                    "matched_pattern": pattern.pattern,
                    "risk_level": "high",
                }
        return {"safe": True, "matched_pattern": None, "risk_level": "low"}

    def sanitise(self, text: str) -> str:
        """
        TECHNICAL: Removes all matched injection patterns from text by replacing
                   them with '[removed]'. Used for low-risk matches where we
                   want to clean rather than reject the entire message.

        PLAIN ENGLISH: Cleans up a message by removing the problematic parts
                       instead of blocking it completely — useful for minor
                       accidental trigger words.

        Args:
            text: Raw input string to sanitise.

        Returns:
            Cleaned string with injection patterns replaced.

        Phase: 3 | Sprint: R2 | Author: Cursor
        """
        cleaned = text
        for pattern in COMPILED_PATTERNS:
            cleaned = pattern.sub("[removed]", cleaned)
        return cleaned


class LLMInputGuardMiddleware(BaseHTTPMiddleware):
    """
    TECHNICAL: Starlette/FastAPI middleware that applies LLMInputGuard to all
               incoming requests whose path starts with a protected prefix
               (/api/coaching or /api/rag). Returns HTTP 400 if injection
               detected, otherwise passes request through unchanged.

    PLAIN ENGLISH: Automatically checks every coaching and RAG request before
                   it reaches the AI. Blocks the request if it looks unsafe.

    Phase: 3 | Sprint: R2 | Author: Cursor
    """

    PROTECTED_PATHS: list[str] = ["/api/coaching", "/api/rag"]

    async def dispatch(self, request: Request, call_next):
        """
        TECHNICAL: Intercepts requests to PROTECTED_PATHS, reads the raw body,
                   runs LLMInputGuard.scan(), raises HTTP 400 on positive match,
                   otherwise calls call_next(request) to continue the pipeline.

        PLAIN ENGLISH: Checks coaching and RAG requests for safety before
                       letting them reach the AI handler.

        Args:
            request: Incoming Starlette/FastAPI request object.
            call_next: Next handler in the middleware chain.

        Returns:
            Response from the next handler, or HTTP 400 if injection detected.

        Phase: 3 | Sprint: R2 | Author: Cursor
        """
        if any(request.url.path.startswith(p) for p in self.PROTECTED_PATHS):
            try:
                body = await request.body()
                text = body.decode("utf-8", errors="ignore")
                guard = LLMInputGuard()
                result = guard.scan(text)
                if not result["safe"]:
                    logger.warning(
                        "INJECTION_BLOCKED: path=%s pattern=%s",
                        request.url.path,
                        result["matched_pattern"],
                    )
                    raise HTTPException(
                        status_code=400,
                        detail="Request contains disallowed content.",
                    )
            except HTTPException:
                raise
            except Exception as exc:
                logger.error("InputGuard middleware error: %s", exc)
        return await call_next(request)
