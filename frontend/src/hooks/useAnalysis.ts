import { useCallback, useEffect, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export interface BlunderItem {
  id?: string;
  move_number: number;
  uci: string;
  fen_before: string;
  eval_drop_centipawns: number;
  coaching_text: string;
}

export function useAnalysis(gameId: string, token: string) {
  const [status, setStatus] = useState<"pending" | "complete">("pending");
  const [blunders, setBlunders] = useState<BlunderItem[]>([]);
  const [streamingText, setStreamingText] = useState<Record<number, string>>({});

  const pollStatus = useCallback(async () => {
    const res = await fetch(`${API_URL}/api/v1/analysis/${gameId}/status`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (res.ok) {
      const data = await res.json();
      if (data.status === "complete") {
        setStatus("complete");
        const blRes = await fetch(`${API_URL}/api/v1/analysis/${gameId}/blunders`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (blRes.ok) setBlunders(await blRes.json());
      }
    }
  }, [gameId, token]);

  useEffect(() => {
    pollStatus();
    const interval = setInterval(pollStatus, 3000);
    return () => clearInterval(interval);
  }, [pollStatus]);

  useEffect(() => {
    const es = new EventSource(
      `${API_URL}/api/v1/analysis/${gameId}/stream?token=${encodeURIComponent(token)}`
    );

    es.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.token && data.blunder_id) {
        setStreamingText((prev) => ({
          ...prev,
          [data.blunder_id]: (prev[data.blunder_id] || "") + data.token,
        }));
      }
      if (data.status === "complete") {
        setStatus("complete");
        pollStatus();
        es.close();
      }
    };

    return () => es.close();
  }, [gameId, token, pollStatus]);

  return { status, blunders, streamingText };
}
