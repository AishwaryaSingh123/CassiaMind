import asyncio
import json
import logging
from typing import Any

import chess
import chess.engine
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)

def analyze_fen(engine: chess.engine.SimpleEngine, fen: str, time_limit: float = 0.5) -> dict[str, Any]:
    board = chess.Board(fen)
    info = engine.analyse(board, chess.engine.Limit(time=time_limit))
    
    eval_score = info.get("score")
    if eval_score is not None:
        if eval_score.is_mate():
            mate_moves = eval_score.mate()
            # mate in X for white (positive) or black (negative)
            score_type = "mate"
            score_value = mate_moves
        else:
            score_type = "cp"
            # perspective of White
            score_value = eval_score.white().score()
    else:
        score_type = "cp"
        score_value = 0

    pv = info.get("pv", [])
    best_move = pv[0].uci() if pv else None
    
    return {
        "type": "EVAL",
        "fen": fen,
        "score_type": score_type,
        "score_value": score_value,
        "depth": info.get("depth", 0),
        "best_move": best_move,
        "pv": [m.uci() for m in pv]
    }

@router.websocket("/engine")
async def engine_ws(websocket: WebSocket) -> None:
    await websocket.accept()
    settings = get_settings()
    
    try:
        engine = chess.engine.SimpleEngine.popen_uci(settings.STOCKFISH_PATH)
    except Exception as e:
        logger.error(f"Failed to start Stockfish engine: {e}")
        await websocket.close(code=1011)
        return

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "ERROR", "message": "Invalid JSON"})
                continue
                
            msg_type = data.get("type")
            if msg_type == "EVALUATE":
                fen = data.get("fen")
                if not fen:
                    continue
                try:
                    result = await asyncio.to_thread(analyze_fen, engine, fen, 0.5)
                    await websocket.send_json(result)
                except Exception as eval_err:
                    logger.error(f"Engine evaluation error: {eval_err}")
                    await websocket.send_json({"type": "ERROR", "message": "Engine evaluation failed"})
            elif msg_type == "PING":
                await websocket.send_json({"type": "PONG"})
    except WebSocketDisconnect:
        pass
    finally:
        engine.quit()
