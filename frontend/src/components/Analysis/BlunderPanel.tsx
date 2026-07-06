import { useAnalysis } from "../../hooks/useAnalysis";

interface Props {
  gameId: string;
  token: string;
}

function fenThumbnail(fen: string) {
  return `https://lichess1.org/export/fen.gif?fen=${encodeURIComponent(fen)}&theme=brown&piece=cburnett&size=2`;
}

export default function BlunderPanel({ gameId, token }: Props) {
  const { status, blunders, streamingText } = useAnalysis(gameId, token);

  return (
    <div className="bg-panel rounded-xl p-6 space-y-4">
      <h2 className="text-lg font-semibold text-accent">Post-Game Analysis</h2>

      {status === "pending" && blunders.length === 0 && (
        <div className="space-y-3">
          <div className="skeleton h-24 w-full" />
          <div className="skeleton h-24 w-full" />
          <p className="text-sm text-gray-400">Analysing blunders with Stockfish & Gemini…</p>
        </div>
      )}

      {blunders.map((b) => (
        <div
          key={b.id ?? b.move_number}
          className="border border-gray-700 rounded-lg p-4 space-y-2 blunder-pulse"
        >
          <div className="flex items-start gap-4">
            <img
              src={fenThumbnail(b.fen_before)}
              alt={`Position at move ${b.move_number}`}
              className="w-16 h-16 rounded"
            />
            <div className="flex-1">
              <div className="flex justify-between items-center">
                <span className="font-mono text-sm">
                  Move {b.move_number}: {b.uci}
                </span>
                <span className="text-danger font-mono text-sm">-{b.eval_drop_centipawns}cp</span>
              </div>
              <div className="mt-2 h-2 bg-surface rounded overflow-hidden">
                <div
                  className="h-full bg-danger"
                  style={{ width: `${Math.min(100, b.eval_drop_centipawns / 5)}%` }}
                />
              </div>
              <p className="mt-3 text-sm text-gray-300 leading-relaxed">
                {streamingText[b.move_number] || b.coaching_text || "Generating coaching feedback…"}
              </p>
            </div>
          </div>
        </div>
      ))}

      {status === "complete" && blunders.length === 0 && (
        <p className="text-gray-400">No significant blunders detected. Well played!</p>
      )}
    </div>
  );
}
