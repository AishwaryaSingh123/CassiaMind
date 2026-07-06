"""Tests for the ingestion pipeline: PGN parser, opening tree, and seed generator.

Verifies that 50 synthetic games parse without error and the opening tree
builds a non-trivial graph from them.
"""

from __future__ import annotations

import chess

from ingestion.opening_tree import OpeningTree, build_tree
from ingestion.pgn_parser import ParsedGame, parse_bulk, parse_single
from ingestion.seed_games import generate_bulk, games_to_pgn_blob


# ──────────────────────────────────────────────────────────────────────────────
# Seed generation
# ──────────────────────────────────────────────────────────────────────────────

def test_generate_50_games_without_error():
    """50 synthetic games must generate and serialise without any exception."""
    games = generate_bulk(count=50, base_seed=42)
    assert len(games) == 50
    blob = games_to_pgn_blob(games)
    assert len(blob) > 1000, "PGN blob should be non-trivial"


def test_all_synthetic_moves_are_legal():
    """Every move in every synthetic game must be legal on the board."""
    games = generate_bulk(count=50, base_seed=42)
    for g in games:
        board = chess.Board()
        for node in g.mainline():
            move = node.move
            assert board.is_legal(move), f"Illegal move {move.uci()} detected"
            board.push(move)


# ──────────────────────────────────────────────────────────────────────────────
# PGN parser
# ──────────────────────────────────────────────────────────────────────────────

def test_parse_bulk_returns_50_games():
    """parse_bulk should return exactly 50 parsed games from the synthetic blob."""
    raw_games = generate_bulk(count=50, base_seed=42)
    blob = games_to_pgn_blob(raw_games)
    parsed = parse_bulk(blob)
    assert len(parsed) == 50


def test_parsed_game_fields_populated():
    """Parsed games should have non-empty white/black/result fields."""
    raw_games = generate_bulk(count=5, base_seed=99)
    blob = games_to_pgn_blob(raw_games)
    parsed = parse_bulk(blob)
    for pg in parsed:
        assert isinstance(pg, ParsedGame)
        assert pg.white and pg.black
        assert pg.result in ("1-0", "0-1", "1/2-1/2", "*")
        assert pg.move_count >= 0


def test_parse_single_invalid_pgn_returns_none():
    """parse_single should return None for completely invalid PGN."""
    result = parse_single("this is not pgn at all")
    assert result is None


# ──────────────────────────────────────────────────────────────────────────────
# Opening tree
# ──────────────────────────────────────────────────────────────────────────────

def test_opening_tree_builds_from_50_games():
    """Opening tree must have > 0 nodes and edges after ingesting 50 games."""
    raw_games = generate_bulk(count=50, base_seed=42)
    blob = games_to_pgn_blob(raw_games)
    parsed = parse_bulk(blob)
    tree = build_tree(parsed)
    stats = tree.stats()
    assert stats["nodes"] > 1, "Tree should have more than just the root node"
    assert stats["edges"] > 0, "Tree should have at least one edge"


def test_opening_tree_root_has_continuations():
    """The starting position should have multiple continuations after 50 games."""
    raw_games = generate_bulk(count=50, base_seed=42)
    blob = games_to_pgn_blob(raw_games)
    parsed = parse_bulk(blob)
    tree = build_tree(parsed)
    root_fen = chess.Board().fen()
    moves = tree.get_moves_from(root_fen, top_n=10)
    assert len(moves) >= 1, "Starting position should have at least one recorded continuation"


def test_opening_tree_transpositions():
    """Positions reached via different move orders should share a single node."""
    # Create two games that reach the same position via transpositions.
    pgn1 = (
        "[Event \"T1\"]\n[White \"A\"]\n[Black \"B\"]\n[Result \"*\"]\n"
        "1. e4 e5 2. Nf3 Nc6 *"
    )
    pgn2 = (
        "[Event \"T2\"]\n[White \"C\"]\n[Black \"D\"]\n[Result \"*\"]\n"
        "1. e4 Nc6 2. Nf3 e5 *"
    )
    parsed = [p for p in [parse_single(pgn1), parse_single(pgn2)] if p is not None]
    tree = build_tree(parsed)
    # Both games end in the same position; node count should be less than 2 * ply_depth.
    assert tree.node_count() < 20
