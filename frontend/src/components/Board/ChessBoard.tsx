import { Chessboard } from "react-chessboard";

interface Props {
  fen: string;
  orientation: "white" | "black";
  onMove: (uci: string) => void;
  lastMove: { from: string; to: string } | null;
  blunderSquares: string[];
  disabled?: boolean;
}

export default function ChessBoard({
  fen,
  orientation,
  onMove,
  lastMove,
  blunderSquares,
  disabled,
}: Props) {
  const customSquareStyles: Record<string, React.CSSProperties> = {};

  if (lastMove) {
    customSquareStyles[lastMove.from] = { background: "rgba(127, 166, 80, 0.4)" };
    customSquareStyles[lastMove.to] = { background: "rgba(127, 166, 80, 0.4)" };
  }

  for (const sq of blunderSquares) {
    customSquareStyles[sq] = {
      ...customSquareStyles[sq],
      boxShadow: "inset 0 0 0 3px rgba(224, 85, 85, 0.8)",
    };
  }

  return (
    <div className="rounded-lg overflow-hidden shadow-2xl">
      <Chessboard
        position={fen}
        boardOrientation={orientation}
        arePiecesDraggable={!disabled}
        customSquareStyles={customSquareStyles}
        onPieceDrop={(source: string, target: string) => {
          if (disabled) return false;
          onMove(`${source}${target}`);
          return true;
        }}
        customDarkSquareStyle={{ backgroundColor: "#b58863" }}
        customLightSquareStyle={{ backgroundColor: "#f0d9b5" }}
      />
    </div>
  );
}
