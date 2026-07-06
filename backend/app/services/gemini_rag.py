"""Gemini multi-agent RAG coaching engine for CaissaMinds.

Two cooperative agents:

- **Agent A** (``retrieve_context``):  Embeds the current FEN and queries the
  ChromaDB vector store for the player's past similar blunders.  Returns a
  plain-text context string.

- **Agent B** (``generate_narrative``):  Accepts the context from Agent A plus
  raw engine evaluation data, constructs a prompt within the 2,000-token budget,
  and calls ``gemini-2.0-flash`` to produce a human-readable coaching narrative.

Token budget
------------
Hard cap: **2,000 tokens** per Gemini call.  Enforced via ``tiktoken``
(``cl100k_base`` encoding) with an ``assert`` so tests will surface violations.
"""

from __future__ import annotations

import logging
from typing import AsyncGenerator

import tiktoken
from google import genai

from app.config import get_settings
from app.core.chroma_store import query_similar_blunders, upsert_position

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-004"
GENERATION_MODEL = "gemini-2.0-flash"
TOKEN_BUDGET = 2000

# Shared tiktoken encoder — cl100k_base is Gemini-compatible for approximation.
_enc = tiktoken.get_encoding("cl100k_base")

_client: genai.Client | None = None


def get_gemini_client() -> genai.Client:
    """Return (or lazily initialise) the shared Gemini API client."""
    global _client
    if _client is None:
        settings = get_settings()
        _client = genai.Client(api_key=settings.GOOGLE_API_KEY)
    return _client


def count_tokens(text: str) -> int:
    """Return the tiktoken token count for *text* using cl100k_base encoding.

    Used to enforce the 2,000-token prompt budget before sending to Gemini.
    """
    return len(_enc.encode(text))


def embed_text(text: str) -> list[float]:
    """Embed *text* using the Gemini text-embedding model.

    Returns a list of floats suitable for ChromaDB upsert / query.
    """
    client = get_gemini_client()
    result = client.models.embed_content(model=EMBEDDING_MODEL, contents=text)
    return list(result.embeddings[0].values)


# ---------------------------------------------------------------------------
# Agent A — Context Retriever
# ---------------------------------------------------------------------------

def retrieve_context(player_id: str, fen: str, top_k: int = 5) -> str:
    """**Agent A**: Retrieve positional context from the vector store.

    Embeds *fen* and queries ChromaDB for the player's most similar past
    blunders.  Returns a newline-delimited context string for Agent B.

    Args:
        player_id: UUID string identifying the player.
        fen:       FEN string of the current position.
        top_k:     Maximum number of similar blunders to retrieve.

    Returns:
        A plain-text summary of past similar mistakes, or a fallback message
        when no history exists yet.
    """
    query_embedding = embed_text(f"FEN: {fen}")
    similar = query_similar_blunders(player_id, fen, query_embedding, top_k=top_k)
    context_lines = [s.get("document", "") for s in similar if s.get("document")]
    if context_lines:
        return "\n".join(context_lines)
    return "No similar past mistakes found in your game history."


# ---------------------------------------------------------------------------
# Agent B — Narrative Generator
# ---------------------------------------------------------------------------

def build_coaching_prompt(
    fen: str,
    uci: str,
    san: str,
    eval_drop: int,
    retrieved_context: str,
) -> str:
    """Build the coaching prompt from Agent A's context and engine evaluation.

    The prompt is deliberately compact to stay within the 2,000-token budget.
    """
    return (
        "You are a chess coach analysing a player's recurring tactical weaknesses.\n\n"
        f"Current blunder:\n"
        f"- Position (FEN): {fen}\n"
        f"- Move played: {uci} ({san})\n"
        f"- Engine evaluation dropped by {eval_drop} centipawns\n\n"
        f"Similar past mistakes by this player:\n{retrieved_context}\n\n"
        "Provide a 3–4 sentence plain-English coaching note. Identify the tactical theme missed "
        "(fork, pin, skewer, back-rank, etc.), explain why the move was a mistake, and give one "
        "concrete improvement heuristic the player can apply in future games. Be direct and specific."
    )


def generate_narrative(
    fen: str,
    uci: str,
    san: str,
    eval_drop: int,
    retrieved_context: str,
) -> str:
    """**Agent B**: Generate a coaching narrative from Agent A's context.

    Enforces the 2,000-token budget with a tiktoken assertion before sending
    the prompt to Gemini.

    Args:
        fen:               FEN of the blunder position.
        uci:               UCI string of the blunder move.
        san:               SAN string of the blunder move.
        eval_drop:         Centipawn evaluation drop after the blunder.
        retrieved_context: Plain-text output from Agent A (``retrieve_context``).

    Returns:
        Human-readable coaching narrative as a string.
    """
    prompt = build_coaching_prompt(fen, uci, san, eval_drop, retrieved_context)
    token_count = count_tokens(prompt)
    assert token_count < TOKEN_BUDGET, (
        f"Prompt exceeded budget: {token_count} tokens (limit {TOKEN_BUDGET})"
    )
    client = get_gemini_client()
    response = client.models.generate_content(model=GENERATION_MODEL, contents=prompt)
    return response.text or ""


# ---------------------------------------------------------------------------
# Convenience wrappers (maintain backward-compat with post_game.py callers)
# ---------------------------------------------------------------------------

def generate_coaching_text(
    fen: str,
    uci: str,
    san: str,
    eval_drop: int,
    player_id: str,
) -> str:
    """Full RAG pipeline: Agent A → Agent B → coaching text.

    This is the primary entry point called by the Celery post-game task.
    """
    context = retrieve_context(player_id, fen)
    return generate_narrative(fen, uci, san, eval_drop, context)


async def stream_coaching_text(
    fen: str,
    uci: str,
    san: str,
    eval_drop: int,
    player_id: str,
) -> AsyncGenerator[str, None]:
    """Streaming variant: Agent A → Agent B streaming → token chunks.

    Enforces the token budget before initiating the stream.
    """
    client = get_gemini_client()
    context = retrieve_context(player_id, fen)
    prompt = build_coaching_prompt(fen, uci, san, eval_drop, context)
    token_count = count_tokens(prompt)
    assert token_count < TOKEN_BUDGET, (
        f"Prompt exceeded budget: {token_count} tokens (limit {TOKEN_BUDGET})"
    )
    stream = client.models.generate_content_stream(model=GENERATION_MODEL, contents=prompt)
    for chunk in stream:
        if chunk.text:
            yield chunk.text


def store_blunder_embedding(
    fen: str,
    player_id: str,
    uci: str,
    eval_drop: int,
) -> None:
    """Embed and store a blunder position in ChromaDB for future Agent A queries."""
    embedding = embed_text(f"FEN: {fen} | Move: {uci} | Eval drop: {eval_drop}cp")
    upsert_position(fen, player_id, uci, eval_drop, embedding)
