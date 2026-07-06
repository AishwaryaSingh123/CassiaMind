import { useEffect, useRef, useState } from "react";
interface Props {
  jobId: string;
  token: string;
  onClose: () => void;
}

interface LogEntry {
  text: string;
  type: "info" | "success" | "error";
}

export default function ImportStatus({ jobId, token, onClose }: Props) {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [progress, setProgress] = useState({ found: 0, imported: 0, skipped: 0 });
  const [done, setDone] = useState(false);
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const es = new EventSource(
      `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/v1/import/${jobId}/stream?token=${encodeURIComponent(token)}`
    );

    es.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.event === "progress") {
        setProgress({
          found: data.games_found ?? 0,
          imported: data.games_imported ?? 0,
          skipped: data.games_skipped ?? 0,
        });
        setLogs((prev) => [
          ...prev,
          {
            text: `Found ${data.games_found} · Imported ${data.games_imported} · Skipped ${data.games_skipped}`,
            type: "info",
          },
        ]);
      } else if (data.event === "completed") {
        setDone(true);
        setLogs((prev) => [
          ...prev,
          { text: `Complete — ${data.total_imported} games imported, analysis queued`, type: "success" },
        ]);
        es.close();
      } else if (data.event === "error") {
        setLogs((prev) => [...prev, { text: data.message || "Import failed", type: "error" }]);
        es.close();
      }
    };

    return () => es.close();
  }, [jobId, token]);

  useEffect(() => {
    logRef.current?.scrollTo(0, logRef.current.scrollHeight);
  }, [logs]);

  const pct = progress.found > 0 ? Math.round((progress.imported / progress.found) * 100) : 0;

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-panel rounded-xl w-full max-w-lg p-6 space-y-4 border border-gray-700">
        <h3 className="text-lg font-semibold">Import Progress</h3>

        <div className="h-2 bg-surface rounded overflow-hidden">
          <div className="h-full bg-accent transition-all" style={{ width: `${pct}%` }} />
        </div>
        <p className="text-sm text-gray-400 font-mono">
          {progress.imported} / {progress.found || "…"} games
        </p>

        <div
          ref={logRef}
          className="bg-surface rounded p-3 h-40 overflow-y-auto font-mono text-xs space-y-1"
        >
          {logs.length === 0 && <p className="text-gray-500">Waiting for import to start…</p>}
          {logs.map((log, i) => (
            <p
              key={i}
              className={
                log.type === "success"
                  ? "text-accent"
                  : log.type === "error"
                  ? "text-danger"
                  : "text-gray-300"
              }
            >
              {">"} {log.text}
            </p>
          ))}
        </div>

        <div className="flex gap-2">
          {done && (
            <button
              onClick={() => (window.location.hash = "#history")}
              className="flex-1 py-2 bg-accent text-white rounded text-sm"
            >
              View analysed games
            </button>
          )}
          <button onClick={onClose} className="px-4 py-2 border border-gray-600 rounded text-sm">
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
