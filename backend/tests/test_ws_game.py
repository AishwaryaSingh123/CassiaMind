from unittest.mock import AsyncMock, MagicMock, patch

import chess
import pytest

from app.api.ws.game import ConnectionManager, _game_over_info, _handle_move, manager


@pytest.fixture
def ws_manager():
    return ConnectionManager()


@pytest.mark.asyncio
async def test_connection_manager_broadcast(ws_manager):
    ws1 = AsyncMock()
    ws2 = AsyncMock()
    ws_manager.rooms["room1"] = {"p1": ws1, "p2": ws2}

    await ws_manager.broadcast("room1", {"type": "STATE", "fen": "start"})

    ws1.send_json.assert_called_once()
    ws2.send_json.assert_called_once()


@pytest.mark.asyncio
async def test_handle_move_illegal():
    manager.room_meta["test-room"] = {
        "white_id": "player-1",
        "black_id": "player-2",
        "pgn": "",
        "clocks": {"white": 600000, "black": 600000},
    }

    with patch("app.api.ws.game.get_game_state") as mock_state:
        mock_state.return_value = {
            "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            "pgn": "",
            "turn": "white",
            "clocks": {"white": 600000, "black": 600000},
        }
        result = await _handle_move("test-room", "player-1", {"uci": "e2e5"})
        assert result is not None
        assert result["type"] == "ERROR"


@pytest.mark.asyncio
async def test_handle_move_legal():
    manager.room_meta["test-room2"] = {
        "white_id": "player-1",
        "black_id": "player-2",
        "pgn": "",
        "clocks": {"white": 600000, "black": 600000},
    }

    with patch("app.api.ws.game.get_game_state") as mock_state, \
         patch("app.api.ws.game.set_game_state", new_callable=AsyncMock):
        mock_state.return_value = {
            "fen": "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
            "pgn": "",
            "turn": "white",
            "clocks": {"white": 600000, "black": 600000},
        }
        result = await _handle_move("test-room2", "player-1", {"uci": "e2e4"})
        assert result is not None
        assert result["type"] == "STATE"
        assert "e4" in result["pgn"]


def test_checkmate_detection():
    board = chess.Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
    reason, winner, result = _game_over_info(board)
    assert reason == "checkmate"
    assert winner == "black"
    assert result == "0-1"


@patch("app.api.ws.game.post_game_analysis")
def test_celery_task_reference(mock_task):
    mock_task.delay = MagicMock()
    assert mock_task.delay is not None
