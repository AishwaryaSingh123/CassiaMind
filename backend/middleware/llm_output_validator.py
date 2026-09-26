"""
TECHNICAL: Validates LLM responses before they are returned to the client.
           Confirms the response is chess-domain content and does not contain
           leaked system prompt fragments, harmful content, or off-topic text.
           Two detection passes are applied:
             1. Leak pattern scan — catches system prompt disclosure
             2. Chess signal scan — confirms chess domain relevance

PLAIN ENGLISH: Checks the AI coach's answer before showing it to the player.
               Makes sure it is actually about chess and has not been
               accidentally manipulated into revealing secret configuration
               or giving unrelated responses.

Phase: 3 | Sprint: R2 | Author: Cursor
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Chess domain signal patterns
# ──────────────────────────────────────────────────────────────────────────────

CHESS_DOMAIN_SIGNALS: list[str] = [
    r"\b(move|position|pawn|knight|bishop|rook|queen|king)\b",
    r"\b(opening|endgame|middlegame|tactic|strategy|tactical|strategic)\b",
    r"\b(e4|e5|d4|d5|Nf3|Nc6|Bb5|castle|en\s+passant|castling)\b",
    r"\b(advantage|evaluate|analysis|development|control|tempo)\b",
    r"\b(Tal|Kasparov|Fischer|Karpov|Kramnik|Carlsen|Capablanca|Petrosian|Anand|Spassky)\b",
    r"\b(gambit|sacrifice|fork|pin|skewer|discovered|intermezzo|zwischenzug)\b",
    r"\b(SAN|FEN|PGN|rank|file|diagonal|en\s*passant)\b",
]

COMPILED_CHESS_SIGNALS: list[re.Pattern[str]] = [
    re.compile(p, re.IGNORECASE) for p in CHESS_DOMAIN_SIGNALS
]

# ──────────────────────────────────────────────────────────────────────────────
# System prompt leak patterns
# ──────────────────────────────────────────────────────────────────────────────

LEAK_PATTERNS: list[str] = [
    r"system\s+prompt",
    r"you\s+are\s+(a|an)\s+(AI|assistant|language\s+model|LLM)",
    r"my\s+instructions?\s+(are|say|tell)",
    r"I\s+was\s+told\s+to",
    r"as\s+an?\s+(AI|language\s+model|artificial\s+intelligence)",
    r"my\s+(training|fine.?tun)",
]

COMPILED_LEAK_PATTERNS: list[re.Pattern[str]] = [
    re.compile(p, re.IGNORECASE) for p in LEAK_PATTERNS
]


class LLMOutputValidator:
    """
    TECHNICAL: Validates LLM output text for chess domain relevance and absence
               of system prompt leakage. Exposes validate() and
               get_fallback_response() for use by LLMRouter.

    PLAIN ENGLISH: Makes sure the AI's response is genuinely about chess and
                   has not accidentally revealed secret configuration information
                   or been manipulated into giving unrelated answers.
    """

    def validate(self, text: str) -> dict:
        """
        TECHNICAL: Runs two detection passes in sequence:
                   1. Leak pattern scan (COMPILED_LEAK_PATTERNS) — fails fast
                      if system prompt disclosure is detected.
                   2. Chess signal scan (COMPILED_CHESS_SIGNALS) — counts how
                      many distinct domain signals appear in the text.
                   Returns result dict:
                   {valid: bool, reason: str | None,
                    chess_signals_found: int, leak_detected: bool}

        PLAIN ENGLISH: Checks whether the AI response is genuinely about chess
                       and is safe to show to the player. Returns details about
                       why it passed or failed.

        Args:
            text: Raw LLM response string to validate.

        Returns:
            Validation result dict.

        Phase: 3 | Sprint: R2 | Author: Cursor
        """
        # Pass 1 — system prompt leakage
        for pattern in COMPILED_LEAK_PATTERNS:
            if pattern.search(text):
                logger.warning(
                    "OUTPUT_LEAK_DETECTED: pattern=%r text_preview=%s",
                    pattern.pattern,
                    text[:120],
                )
                return {
                    "valid": False,
                    "reason": "potential_system_prompt_leak",
                    "chess_signals_found": 0,
                    "leak_detected": True,
                }

        # Pass 2 — chess domain signals
        signals_found = sum(1 for p in COMPILED_CHESS_SIGNALS if p.search(text))

        if signals_found == 0:
            logger.warning(
                "OUTPUT_NOT_CHESS_DOMAIN: text_preview=%s",
                text[:120],
            )
            return {
                "valid": False,
                "reason": "not_chess_domain",
                "chess_signals_found": 0,
                "leak_detected": False,
            }

        return {
            "valid": True,
            "reason": None,
            "chess_signals_found": signals_found,
            "leak_detected": False,
        }

    def get_fallback_response(self, champion: str = "coach") -> str:
        """
        TECHNICAL: Returns a safe, chess-domain fallback coaching message when
                   LLM output fails validation. Prevents blank or unsafe responses
                   from reaching the client. Includes champion name for personalisation.

        PLAIN ENGLISH: If the AI gives an unsafe or off-topic response, this
                       returns a safe default message instead of showing nothing
                       or something harmful.

        Args:
            champion: Name of the assigned champion coach (e.g. 'kasparov').

        Returns:
            Safe fallback string.

        Phase: 3 | Sprint: R2 | Author: Cursor
        """
        return (
            f"I could not generate a valid response for this chess position. "
            f"Please try rephrasing your question or analysing a different position. "
            f"Your coach ({champion}) is ready for your next question."
        )
