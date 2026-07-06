import { useCallback, useEffect, useReducer, useRef } from "react";
import { gameReducer, initialGameState, type GameState } from "../store/gameSlice";

const WS_URL = import.meta.env.VITE_API_URL?.replace(/^http/, "ws") || "ws://localhost:8000";

export function useGameSocket(roomId: string, token: string | null) {
  const [gameState, dispatch] = useReducer(gameReducer, initialGameState);
  const wsRef = useRef<WebSocket | null>(null);
  const lastUciRef = useRef<string | null>(null);

  useEffect(() => {
    if (!token) return;

    const ws = new WebSocket(`${WS_URL}/ws/game/${roomId}?token=${token}`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "STATE") {
        dispatch({
          type: "STATE",
          fen: data.fen,
          pgn: data.pgn,
          turn: data.turn,
          clocks: data.clocks,
          white_id: data.white_id,
          black_id: data.black_id,
        });
        if (lastUciRef.current) {
          const from = lastUciRef.current.slice(0, 2);
          const to = lastUciRef.current.slice(2, 4);
          dispatch({ type: "STATE", ...data, lastMove: { from, to } } as never);
          lastUciRef.current = null;
        }
      } else if (data.type === "GAME_OVER") {
        dispatch({
          type: "GAME_OVER",
          reason: data.reason,
          winner: data.winner,
          game_id: data.game_id,
        });
      } else if (data.type === "ERROR") {
        dispatch({ type: "ERROR", message: data.message });
      }
    };

    return () => {
      ws.close();
    };
  }, [roomId, token]);

  const sendMove = useCallback((uci: string) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    lastUciRef.current = uci;
    wsRef.current.send(
      JSON.stringify({
        type: "MOVE",
        uci,
        fen: gameState.fen,
        clock_remaining_ms: gameState.clocks[gameState.turn],
      })
    );
  }, [gameState.fen, gameState.clocks, gameState.turn]);

  const resign = useCallback(() => {
    wsRef.current?.send(JSON.stringify({ type: "RESIGN" }));
  }, []);

  return { gameState: gameState as GameState, sendMove, resign };
}
