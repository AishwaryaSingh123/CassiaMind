import { useCallback, useEffect, useRef, useState } from "react";

const WS_URL = import.meta.env.VITE_API_URL?.replace(/^http/, "ws") || "ws://localhost:8000";

export interface EngineEval {
  fen: string;
  score_type: "cp" | "mate";
  score_value: number;
  depth: number;
  best_move: string | null;
  pv: string[];
}

export function useEngineSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const [evaluation, setEvaluation] = useState<EngineEval | null>(null);

  useEffect(() => {
    const ws = new WebSocket(`${WS_URL}/ws/engine`);
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === "EVAL") {
        setEvaluation(data as EngineEval);
      }
    };

    return () => {
      ws.close();
    };
  }, []);

  const evaluate = useCallback((fen: string) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "EVALUATE", fen }));
    }
  }, []);

  return { evaluation, evaluate };
}
