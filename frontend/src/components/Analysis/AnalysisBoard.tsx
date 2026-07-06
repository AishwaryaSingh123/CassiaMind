import { Chess } from "chess.js";
import { useCallback, useEffect, useState } from "react";
import ChessBoard from "../Board/ChessBoard";
import { useEngineSocket } from "../../hooks/useEngineSocket";

export default function AnalysisBoard() {
  const [chess] = useState(new Chess());
  const [fen, setFen] = useState(chess.fen());
  const [pgnInput, setPgnInput] = useState("");
  const { evaluation, evaluate } = useEngineSocket();

  // Evaluate the position whenever it changes
  useEffect(() => {
    evaluate(fen);
  }, [fen, evaluate]);

  const onMove = useCallback(
    (uci: string) => {
      try {
        const from = uci.slice(0, 2);
        const to = uci.slice(2, 4);
        const promotion = uci.length > 4 ? uci[4] : undefined;
        
        chess.move({ from, to, promotion });
        setFen(chess.fen());
      } catch (e) {
        console.error("Invalid move", e);
      }
    },
    [chess]
  );

  const loadPgn = useCallback(() => {
    try {
      chess.loadPgn(pgnInput);
      setFen(chess.fen());
    } catch (e) {
      alert("Invalid PGN");
    }
  }, [chess, pgnInput]);

  const resetBoard = useCallback(() => {
    chess.reset();
    setFen(chess.fen());
  }, [chess]);

  const undoMove = useCallback(() => {
    chess.undo();
    setFen(chess.fen());
  }, [chess]);

  // Format eval to human readable (e.g. +1.5 or M3)
  let evalText = "0.0";
  let evalFill = 50; // percentage for the bar (white advantage = >50%)

  if (evaluation) {
    if (evaluation.score_type === "mate") {
      evalText = `M${Math.abs(evaluation.score_value)}`;
      evalFill = evaluation.score_value > 0 ? 100 : 0;
    } else {
      const cp = evaluation.score_value;
      evalText = (cp > 0 ? "+" : "") + (cp / 100).toFixed(1);
      
      // Map -1000 to 1000 to 0% to 100%
      // A +1 pawn advantage (+100 cp) = 55%
      // A +3 pawn advantage (+300 cp) = 65%
      const clamped = Math.max(-1000, Math.min(1000, cp));
      evalFill = 50 + (clamped / 1000) * 50;
    }
  }

  return (
    <div className="flex flex-col md:flex-row gap-8 max-w-6xl mx-auto mt-8">
      <div className="flex-1 flex gap-4">
        {/* Evaluation Bar */}
        <div className="w-8 bg-[#333] rounded-sm overflow-hidden flex flex-col-reverse relative shadow-lg">
          <div 
            className="w-full bg-[#eee] transition-all duration-300 ease-in-out"
            style={{ height: `${evalFill}%` }}
          />
          <div className={`absolute w-full text-center text-xs font-bold py-1 ${evalFill > 50 ? 'top-0 text-black' : 'bottom-0 text-white'}`}>
            {evalText}
          </div>
        </div>

        <div className="flex-1">
          <ChessBoard
            fen={fen}
            orientation="white"
            onMove={onMove}
            lastMove={null}
            blunderSquares={[]}
          />
        </div>
      </div>

      <div className="flex-1 bg-white/5 rounded-xl p-6 shadow-xl border border-white/10">
        <h2 className="text-2xl font-bold text-white mb-6">Analysis Board</h2>
        
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">
              Import PGN
            </label>
            <textarea
              className="w-full h-32 bg-black/40 border border-white/10 rounded-lg p-3 text-white font-mono text-sm focus:outline-none focus:border-green-500"
              value={pgnInput}
              onChange={(e) => setPgnInput(e.target.value)}
              placeholder="Paste PGN here..."
            />
          </div>
          
          <div className="flex gap-2">
            <button
              onClick={loadPgn}
              className="px-4 py-2 bg-green-600 hover:bg-green-500 text-white rounded-lg font-medium transition-colors"
            >
              Load PGN
            </button>
            <button
              onClick={resetBoard}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-medium transition-colors"
            >
              Reset
            </button>
            <button
              onClick={undoMove}
              className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-medium transition-colors"
            >
              Undo Move
            </button>
          </div>
        </div>

        {evaluation && (
          <div className="mt-8 bg-black/30 rounded-lg p-4">
            <h3 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-3">Engine Eval</h3>
            <div className="grid grid-cols-2 gap-4 text-white">
              <div>
                <span className="text-gray-400 block text-sm">Score</span>
                <span className="font-mono text-lg">{evalText}</span>
              </div>
              <div>
                <span className="text-gray-400 block text-sm">Depth</span>
                <span className="font-mono text-lg">{evaluation.depth}</span>
              </div>
              <div className="col-span-2">
                <span className="text-gray-400 block text-sm">Best Move</span>
                <span className="font-mono text-lg text-green-400">{evaluation.best_move || "-"}</span>
              </div>
              <div className="col-span-2">
                <span className="text-gray-400 block text-sm mb-1">Principal Variation</span>
                <p className="font-mono text-sm text-gray-300 break-words line-clamp-3">
                  {evaluation.pv.join(" ")}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
