/**
 * SparringBot — UI panel for the human-like AI sparring bot (premium feature).
 *
 * Allows the user to select a difficulty, request a bot move, and display the
 * bot's response with a simulated "thinking" animation.
 */

import React, { useState, useCallback } from "react";
import "./SparringBot.css";

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface SparringResponse {
  uci: string;
  san: string;
  think_time_ms: number;
  skill_level: number;
  is_injected_error: boolean;
  legal: boolean;
}

interface SparringBotProps {
  /** Current board FEN — passed from the parent board component. */
  fen: string;
  /** Auth token for API calls. */
  token: string;
  /** Called when the bot produces a move — parent applies it to the board. */
  onMove: (uci: string, san: string) => void;
  /** Whether the bot is playing as the active side (disables button otherwise). */
  isActive: boolean;
}

// ---------------------------------------------------------------------------
// Difficulty presets
// ---------------------------------------------------------------------------

const DIFFICULTY_PRESETS = [
  { label: "Beginner", elo: 800, description: "~800 Elo — makes frequent blunders" },
  { label: "Club Player", elo: 1400, description: "~1400 Elo — solid but missable" },
  { label: "Advanced", elo: 1800, description: "~1800 Elo — rarely blunders" },
  { label: "Expert", elo: 2200, description: "~2200 Elo — near master-level play" },
];

// ---------------------------------------------------------------------------
// Component
// ---------------------------------------------------------------------------

export const SparringBot: React.FC<SparringBotProps> = ({
  fen,
  token,
  onMove,
  isActive,
}) => {
  const [difficulty, setDifficulty] = useState(DIFFICULTY_PRESETS[1]);
  const [thinking, setThinking] = useState(false);
  const [lastMove, setLastMove] = useState<SparringResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const requestMove = useCallback(async () => {
    if (!isActive || thinking) return;
    setThinking(true);
    setError(null);

    try {
      const apiBase = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
      const response = await fetch(`${apiBase}/api/v1/sparring/move`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          fen,
          difficulty: difficulty.elo,
          clock_remaining_ms: 300_000,
          user_blunder_rate: 0.05,
        }),
      });

      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body?.detail ?? `HTTP ${response.status}`);
      }

      const data: SparringResponse = await response.json();

      // Simulate think time with a minimum visual delay.
      const visualDelay = Math.max(data.think_time_ms, 600);
      await new Promise((r) => setTimeout(r, visualDelay));

      setLastMove(data);
      onMove(data.uci, data.san);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Bot failed to produce a move.");
    } finally {
      setThinking(false);
    }
  }, [fen, token, difficulty, isActive, thinking, onMove]);

  return (
    <div className="sparring-panel" role="region" aria-label="Sparring Bot Panel">
      <header className="sparring-header">
        <span className="sparring-icon">🤖</span>
        <h2>AI Sparring Bot</h2>
        <span className="premium-badge">PREMIUM</span>
      </header>

      {/* Difficulty selector */}
      <div className="difficulty-grid" role="radiogroup" aria-label="Bot difficulty">
        {DIFFICULTY_PRESETS.map((preset) => (
          <button
            key={preset.elo}
            id={`difficulty-${preset.elo}`}
            role="radio"
            aria-checked={difficulty.elo === preset.elo}
            className={`difficulty-btn ${difficulty.elo === preset.elo ? "active" : ""}`}
            onClick={() => setDifficulty(preset)}
            disabled={thinking}
          >
            <span className="diff-label">{preset.label}</span>
            <span className="diff-elo">{preset.elo}</span>
          </button>
        ))}
      </div>
      <p className="difficulty-desc">{difficulty.description}</p>

      {/* Request move button */}
      <button
        id="sparring-move-btn"
        className={`move-btn ${thinking ? "thinking" : ""}`}
        onClick={requestMove}
        disabled={!isActive || thinking}
        aria-busy={thinking}
      >
        {thinking ? (
          <>
            <span className="spinner" aria-hidden="true" />
            Bot is thinking…
          </>
        ) : (
          "▶ Get Bot Move"
        )}
      </button>

      {/* Last move display */}
      {lastMove && !thinking && (
        <div className="last-move" aria-live="polite">
          <span className="move-san">{lastMove.san}</span>
          {lastMove.is_injected_error && (
            <span className="blunder-badge" title="Simulated human error">
              ⚠ Human error
            </span>
          )}
          <span className="think-time">thought {lastMove.think_time_ms} ms</span>
        </div>
      )}

      {/* Error display */}
      {error && (
        <div className="sparring-error" role="alert">
          ⚠ {error}
        </div>
      )}

      {!isActive && (
        <p className="inactive-msg">Waiting for opponent's move…</p>
      )}
    </div>
  );
};

export default SparringBot;
