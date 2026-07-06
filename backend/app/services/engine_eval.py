from dataclasses import dataclass

import chess
from stockfish import Stockfish

from app.config import get_settings


@dataclass
class EvalResult:
    centipawns: int
    mate: int | None = None


class EngineEval:
    def __init__(self) -> None:
        settings = get_settings()
        self._engine = Stockfish(path=settings.STOCKFISH_PATH, depth=18)

    def evaluate_fen(self, fen: str) -> EvalResult:
        self._engine.set_fen_position(fen)
        info = self._engine.get_evaluation()
        if info.get("type") == "mate":
            mate = info.get("value", 0)
            cp = 10000 if mate > 0 else -10000
            return EvalResult(centipawns=cp, mate=mate)
        cp = info.get("value", 0)
        return EvalResult(centipawns=cp)

    def eval_for_side(self, fen: str, side: chess.Color) -> int:
        result = self.evaluate_fen(fen)
        cp = result.centipawns
        if chess.Board(fen).turn != side:
            cp = -cp
        return cp


def detect_blunders(pgn: str, threshold_cp: int = 100) -> list[dict]:
    import chess.pgn
    from io import StringIO

    engine = EngineEval()
    game = chess.pgn.read_game(StringIO(pgn))
    if game is None:
        return []

    board = game.board()
    blunders: list[dict] = []
    move_number = 0

    for move in game.mainline_moves():
        move_number += 1
        fen_before = board.fen()
        side = board.turn
        eval_before = engine.eval_for_side(fen_before, side)
        san = board.san(move)

        board.push(move)
        fen_after = board.fen()
        eval_after = engine.eval_for_side(fen_after, side)

        drop = eval_before - eval_after
        if drop > threshold_cp:
            blunders.append(
                {
                    "move_number": move_number,
                    "uci": move.uci(),
                    "san": san,
                    "fen_before": fen_before,
                    "eval_drop": drop,
                }
            )

    return blunders
