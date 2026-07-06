interface Props {
  pgn: string;
}

export default function MoveList({ pgn }: Props) {
  const moves = pgn.trim().split(/\s+/).filter(Boolean);

  return (
    <div className="bg-panel rounded-xl p-4 max-h-48 overflow-y-auto">
      <h3 className="text-sm font-medium text-gray-400 mb-2">Move List</h3>
      <div className="font-mono text-sm flex flex-wrap gap-x-3 gap-y-1">
        {moves.length === 0 ? (
          <span className="text-gray-500">No moves yet</span>
        ) : (
          moves.map((move, i) => (
            <span key={i} className="text-gray-300">
              {move}
            </span>
          ))
        )}
      </div>
    </div>
  );
}
