from app.services.pgn_normaliser import parse_pgn


LICHESS_PGN = """[Event "Rated Rapid game"]
[Site "https://lichess.org/abc123"]
[White "player1"]
[Black "player2"]
[Result "1-0"]
[UTCDate "2024.01.15"]
[UTCTime "12:00:00"]
[TimeControl "600+0"]
[Variant "Standard"]

1. e4 e5 2. Nf3 Nc6 1-0
"""


def test_parse_lichess_pgn():
    game = parse_pgn(LICHESS_PGN, "lichess", "player1")
    assert game is not None
    assert game.external_id == "abc123"
    assert game.white_username == "player1"
    assert game.user_colour == "white"
    assert game.result == "1-0"


def test_skip_non_standard_variant():
    pgn = LICHESS_PGN.replace('[Variant "Standard"]', '[Variant "Chess960"]')
    assert parse_pgn(pgn, "lichess", "player1") is None
