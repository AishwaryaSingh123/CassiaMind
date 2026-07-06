"""PGN batch parser for CaissaMinds ingestion pipeline.

Parses individual or bulk PGN strings into structured game records suitable
for downstream opening-tree construction and blunder analysis.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from io import StringIO
from typing import Iterator

import chess
import chess.pgn

logger = logging.getLogger(__name__)


@dataclass
class ParsedGame:
    """Structured representation of a single parsed PGN game."""

    pgn_text: str
    white: str
    black: str
    result: str  # "1-0" | "0-1" | "1/2-1/2" | "*"
    eco: str | None
    opening: str | None
    time_control: str
    played_at: datetime
    moves_uci: list[str] = field(default_factory=list)
    move_count: int = 0
    is_valid: bool = True
    error: str | None = None


def _parse_date(headers: dict[str, str]) -> datetime:
    """Extract UTC datetime from PGN headers, falling back to now() on failure."""
    utc_date = headers.get("UTCDate", headers.get("Date", ""))
    utc_time = headers.get("UTCTime", headers.get("Time", "00:00:00"))
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y.%m.%d"):
        try:
            return datetime.strptime(f"{utc_date} {utc_time}".strip(), fmt).replace(
                tzinfo=timezone.utc
            )
        except ValueError:
            continue
    return datetime.now(timezone.utc)


def _extract_moves_uci(game: chess.pgn.Game) -> list[str]:
    """Walk the main line and return UCI strings; stops on illegal move detection."""
    board = game.board()
    uci_moves: list[str] = []
    for move in game.mainline_moves():
        if move not in board.legal_moves:
            logger.warning("Illegal move %s encountered; truncating.", move.uci())
            break
        uci_moves.append(move.uci())
        board.push(move)
    return uci_moves


def parse_single(pgn_text: str) -> ParsedGame | None:
    """Parse a single PGN string into a :class:`ParsedGame`.

    Returns ``None`` when the PGN cannot be read at all (empty / malformed).
    A game is considered malformed when both of these are true:
    - It has no ``[Event ...]`` header (not a real PGN game), AND
    - It has zero mainline moves.
    Fields ``is_valid=False`` and ``error`` are set for games with illegal moves.
    """
    game = chess.pgn.read_game(StringIO(pgn_text))
    if game is None:
        return None

    headers = dict(game.headers)
    # Reject bare-text inputs that python-chess can technically "parse"
    # but produce an empty game with only default-sentinel headers (white=? black=?)
    # and zero moves.  This happens with python-chess >= 1.10 on Python 3.11+.
    has_event = "Event" in headers and headers.get("Event", "") not in ("", "?")
    white_real = headers.get("White", "?") not in ("?", "")
    black_real = headers.get("Black", "?") not in ("?", "")
    try:
        moves_uci_check = list(game.mainline_moves())
    except Exception:
        moves_uci_check = []
    if not has_event and not white_real and not black_real and not moves_uci_check:
        return None

    result = headers.get("Result", "*")
    if result not in ("1-0", "0-1", "1/2-1/2"):
        result = "*"

    try:
        moves_uci = _extract_moves_uci(game)
        is_valid = True
        error = None
    except Exception as exc:  # pragma: no cover
        moves_uci = []
        is_valid = False
        error = str(exc)

    return ParsedGame(
        pgn_text=pgn_text.strip(),
        white=headers.get("White", "Unknown"),
        black=headers.get("Black", "Unknown"),
        result=result,
        eco=headers.get("ECO"),
        opening=headers.get("Opening"),
        time_control=headers.get("TimeControl", ""),
        played_at=_parse_date(headers),
        moves_uci=moves_uci,
        move_count=len(moves_uci),
        is_valid=is_valid,
        error=error,
    )


def _split_pgn_blob(blob: str) -> Iterator[str]:
    """Split a multi-game PGN blob into individual PGN strings.

    Uses ``[Event`` tag as the game boundary marker — standard per PGN spec.
    """
    buf: list[str] = []
    for line in blob.splitlines(keepends=True):
        if line.startswith("[Event ") and buf:
            yield "".join(buf).strip()
            buf = []
        buf.append(line)
    if buf:
        tail = "".join(buf).strip()
        if tail:
            yield tail


def parse_bulk(pgn_blob: str, *, stop_on_error: bool = False) -> list[ParsedGame]:
    """Parse a multi-game PGN blob and return a list of :class:`ParsedGame`.

    Args:
        pgn_blob: Raw string containing one or more PGN games.
        stop_on_error: When ``True``, raise on the first parsing failure.
            When ``False`` (default), log and skip bad games.

    Returns:
        List of successfully parsed games (``is_valid`` may be ``False`` for
        games with move-legality issues that were still structurally readable).
    """
    results: list[ParsedGame] = []
    for raw in _split_pgn_blob(pgn_blob):
        try:
            game = parse_single(raw)
            if game is not None:
                results.append(game)
        except Exception as exc:
            if stop_on_error:
                raise
            logger.warning("Skipping unparseable game: %s", exc)
    logger.info("parse_bulk: parsed %d games from blob.", len(results))
    return results


def parse_file(path: str, *, stop_on_error: bool = False) -> list[ParsedGame]:
    """Read a PGN file from *path* and return parsed games.

    The file is read in UTF-8 with latin-1 fallback (common in downloaded PGN
    files from Lichess / Chess.com).
    """
    try:
        with open(path, encoding="utf-8") as fh:
            blob = fh.read()
    except UnicodeDecodeError:
        with open(path, encoding="latin-1") as fh:
            blob = fh.read()
    logger.info("parse_file: loaded %s (%d bytes).", path, len(blob))
    return parse_bulk(blob, stop_on_error=stop_on_error)
