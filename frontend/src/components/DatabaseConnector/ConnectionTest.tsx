interface Props {
  ok: boolean;
  latencyMs: number;
  sampleRows: Record<string, unknown>[];
  loading?: boolean;
}

export default function ConnectionTest({ ok, latencyMs, sampleRows, loading }: Props) {
  if (loading) {
    return (
      <div className="flex items-center gap-3 text-gray-400">
        <div className="w-5 h-5 border-2 border-accent border-t-transparent rounded-full animate-spin" />
        Testing connection…
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className={`flex items-center gap-2 ${ok ? "text-accent" : "text-danger"}`}>
        <span className="text-2xl">{ok ? "✓" : "✗"}</span>
        <span>{ok ? "Connection successful" : "Connection failed"}</span>
        {ok && <span className="text-gray-400 text-sm font-mono">{latencyMs}ms</span>}
      </div>

      {sampleRows.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-xs font-mono">
            <thead>
              <tr className="text-gray-400 border-b border-gray-700">
                {Object.keys(sampleRows[0]).slice(0, 6).map((col) => (
                  <th key={col} className="text-left py-2 pr-4">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sampleRows.slice(0, 3).map((row, i) => (
                <tr key={i} className="border-b border-gray-800">
                  {Object.values(row)
                    .slice(0, 6)
                    .map((val, j) => (
                      <td key={j} className="py-2 pr-4 text-gray-300 truncate max-w-[120px]">
                        {String(val ?? "")}
                      </td>
                    ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
