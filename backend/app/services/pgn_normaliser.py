import re
from dataclasses import dataclass
from datetime import datetime, timezone
from io import StringIO

import chess.pgn


@dataclass
class NormalisedGame:
    external_id: str
    platform: str
    pgn: str
    white_username: str
    black_username: str
    result: str
    time_control: str
    variant: str
    played_at: datetime
    opening_eco: str | None
    opening_name: str | None
    user_colour: str


def _extract_lichess_id(headers: dict[str, str]) -> str:
    site = headers.get("Site", "")
    match = re.search(r"lichess\.org/(\w+)", site)
    if match:
        return match.group(1)
    return headers.get("GameId", site or "unknown")


def _extract_chessdotcom_id(headers: dict[str, str]) -> str:
    link = headers.get("Link", headers.get("Site", ""))
    match = re.search(r"chess\.com/game/(?:live/)?(\d+)", link)
    if match:
        return match.group(1)
    return link or "unknown"


def _parse_datetime(headers: dict[str, str]) -> datetime:
    utc_date = headers.get("UTCDate", headers.get("Date", ""))
    utc_time = headers.get("UTCTime", headers.get("EndTime", headers.get("Time", "00:00:00")))
    for fmt in ("%Y.%m.%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y.%m.%d"):
        try:
            raw = f"{utc_date} {utc_time}".strip()
            return datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return datetime.now(timezone.utc)


def parse_pgn(pgn: str, platform: str, user_username: str) -> NormalisedGame | None:
    game = chess.pgn.read_game(StringIO(pgn))
    if game is None:
        return None

    headers = dict(game.headers)
    variant = headers.get("Variant", headers.get("variant", "standard")).lower()
    if variant not in ("standard", "chess", ""):
        return None

    white = headers.get("White", "Unknown")
    black = headers.get("Black", "Unknown")
    result = headers.get("Result", "*")
    if result not in ("1-0", "0-1", "1/2-1/2"):
        result = "*"

    if white.lower() == user_username.lower():
        user_colour = "white"
    elif black.lower() == user_username.lower():
        user_colour = "black"
    else:
        user_colour = "white"

    if platform == "lichess":
        external_id = _extract_lichess_id(headers)
    elif platform == "chessdotcom":
        external_id = _extract_chessdotcom_id(headers)
    else:
        external_id = headers.get("GameId", headers.get("external_id", "unknown"))

    return NormalisedGame(
        external_id=external_id,
        platform=platform,
        pgn=pgn.strip(),
        white_username=white,
        black_username=black,
        result=result,
        time_control=headers.get("TimeControl", headers.get("time_control", "")),
        variant=variant or "standard",
        played_at=_parse_datetime(headers),
        opening_eco=headers.get("ECO"),
        opening_name=headers.get("Opening"),
        user_colour=user_colour,
    )


def pgn_end_time(pgn: str) -> datetime:
    game = chess.pgn.read_game(StringIO(pgn))
    if game is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    return _parse_datetime(dict(game.headers))
