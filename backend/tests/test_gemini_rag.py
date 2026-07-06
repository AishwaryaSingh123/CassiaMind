"""Tests for the Gemini multi-agent RAG engine.

Validates the Agent A / Agent B split, the tiktoken token-budget assertion,
and the generate_coaching_text backward-compatibility wrapper.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from app.services.gemini_rag import (
    TOKEN_BUDGET,
    build_coaching_prompt,
    count_tokens,
    generate_narrative,
    retrieve_context,
)


# ──────────────────────────────────────────────────────────────────────────────
# count_tokens (Correction 1 — tiktoken, not word split)
# ──────────────────────────────────────────────────────────────────────────────

def test_count_tokens_returns_int():
    result = count_tokens("hello world")
    assert isinstance(result, int)
    assert result > 0


def test_count_tokens_empty_string():
    assert count_tokens("") == 0


def test_count_tokens_long_text_under_budget():
    """A 500-word coaching text should stay well under 2,000 tokens."""
    text = "chess " * 500  # 500 tokens approx
    assert count_tokens(text) < TOKEN_BUDGET


# ──────────────────────────────────────────────────────────────────────────────
# build_coaching_prompt → token-budget assertion
# ──────────────────────────────────────────────────────────────────────────────

def test_coaching_prompt_template():
    prompt = build_coaching_prompt(
        fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        uci="e7e5",
        san="e5",
        eval_drop=150,
        retrieved_context="FEN: ... | Move: d7d5 | Eval drop: 120cp",
    )
    assert "e7e5" in prompt
    assert "150 centipawns" in prompt
    assert "fork, pin, skewer" in prompt
    assert "d7d5" in prompt


def test_coaching_prompt_within_token_budget():
    """The standard coaching prompt must not exceed 2,000 tokens."""
    prompt = build_coaching_prompt(
        fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        uci="e7e5",
        san="e5",
        eval_drop=150,
        retrieved_context="No similar past mistakes found in your game history.",
    )
    token_count = count_tokens(prompt)
    assert token_count < TOKEN_BUDGET, (
        f"Prompt exceeded budget: {token_count} tokens (limit {TOKEN_BUDGET})"
    )


# ──────────────────────────────────────────────────────────────────────────────
# Agent A — retrieve_context
# ──────────────────────────────────────────────────────────────────────────────

@patch("app.services.gemini_rag.get_gemini_client")
@patch("app.services.gemini_rag.query_similar_blunders")
def test_retrieve_context_no_history(mock_query, mock_client):
    """Agent A should return fallback text when no past blunders exist."""
    mock_query.return_value = []
    client = MagicMock()
    mock_client.return_value = client
    client.models.embed_content.return_value = MagicMock(
        embeddings=[MagicMock(values=[0.1] * 768)]
    )
    result = retrieve_context("player-1", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
    assert "No similar" in result


@patch("app.services.gemini_rag.get_gemini_client")
@patch("app.services.gemini_rag.query_similar_blunders")
def test_retrieve_context_with_history(mock_query, mock_client):
    """Agent A should concatenate retrieved documents."""
    mock_query.return_value = [{"document": "Past blunder A"}, {"document": "Past blunder B"}]
    client = MagicMock()
    mock_client.return_value = client
    client.models.embed_content.return_value = MagicMock(
        embeddings=[MagicMock(values=[0.1] * 768)]
    )
    result = retrieve_context("player-1", "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1")
    assert "Past blunder A" in result
    assert "Past blunder B" in result


# ──────────────────────────────────────────────────────────────────────────────
# Agent B — generate_narrative
# ──────────────────────────────────────────────────────────────────────────────

@patch("app.services.gemini_rag.get_gemini_client")
def test_generate_narrative_calls_gemini(mock_client):
    """Agent B must call the Gemini API and return its text response."""
    client = MagicMock()
    mock_client.return_value = client
    client.models.generate_content.return_value = MagicMock(
        text="You missed a knight fork on f7."
    )
    result = generate_narrative(
        fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
        uci="e7e5",
        san="e5",
        eval_drop=120,
        retrieved_context="No similar past mistakes found.",
    )
    assert "fork" in result
    client.models.generate_content.assert_called_once()


@patch("app.services.gemini_rag.get_gemini_client")
def test_generate_narrative_token_budget_assertion(mock_client):
    """Prompts over TOKEN_BUDGET tokens must raise AssertionError before API call."""
    # Build a context that will push the prompt over budget.
    huge_context = "a " * 2000  # ~2000 tokens of context alone
    with pytest.raises(AssertionError, match="Prompt exceeded budget"):
        generate_narrative(
            fen="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1",
            uci="e7e5",
            san="e5",
            eval_drop=120,
            retrieved_context=huge_context,
        )


# ──────────────────────────────────────────────────────────────────────────────
# Backward compatibility — generate_coaching_text
# ──────────────────────────────────────────────────────────────────────────────

@patch("app.services.gemini_rag.get_gemini_client")
def test_generate_coaching_text(mock_client):
    """The backward-compatible wrapper must produce a non-empty result."""
    from app.services.gemini_rag import generate_coaching_text

    client = MagicMock()
    mock_client.return_value = client
    client.models.embed_content.return_value = MagicMock(
        embeddings=[MagicMock(values=[0.1] * 768)]
    )
    client.models.generate_content.return_value = MagicMock(
        text="You missed a fork on the queen."
    )

    with patch("app.services.gemini_rag.query_similar_blunders", return_value=[]):
        result = generate_coaching_text("fen", "e2e4", "e4", 120, "player-1")
    assert "fork" in result
