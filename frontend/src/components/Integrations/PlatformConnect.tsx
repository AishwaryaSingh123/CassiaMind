import { useEffect, useState } from "react";
import { apiFetch, type ImportJob, type PlatformLink } from "../../lib/api";
import ImportStatus from "./ImportStatus";
import SyncHistory from "./SyncHistory";

interface Props {
  token: string;
}

export default function PlatformConnect({ token }: Props) {
  const [links, setLinks] = useState<PlatformLink[]>([]);
  const [chessUsername, setChessUsername] = useState("");
  const [activeJob, setActiveJob] = useState<string | null>(null);
  const [error, setError] = useState("");

  const load = () => apiFetch("/platforms/links", token).then(setLinks).catch(console.error);

  useEffect(() => {
    load();
    const params = new URLSearchParams(window.location.search);
    if (params.get("linked")) load();
  }, [token]);

  const lichess = links.find((l) => l.platform === "lichess");
  const chessdotcom = links.find((l) => l.platform === "chessdotcom");

  const connectLichess = () => {
    window.location.href = `${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/v1/platforms/lichess/auth?token=${token}`;
  };

  const linkChess = async () => {
    setError("");
    try {
      await apiFetch("/platforms/chessdotcom/link", token, {
        method: "POST",
        body: JSON.stringify({ username: chessUsername }),
      });
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to link");
    }
  };

  const triggerImport = async (platform: string, full = false) => {
    const job = await apiFetch("/import/trigger", token, {
      method: "POST",
      body: JSON.stringify({ platform, full_import: full }),
    }) as ImportJob;
    setActiveJob(job.id);
  };

  const toggleSync = async (link: PlatformLink) => {
    await apiFetch(`/platforms/links/${link.id}`, token, {
      method: "PATCH",
      body: JSON.stringify({ sync_enabled: !link.sync_enabled }),
    });
    load();
  };

  const disconnect = async (link: PlatformLink) => {
    await apiFetch(`/platforms/links/${link.id}`, token, { method: "DELETE" });
    load();
  };

  return (
    <div className="space-y-6">
      <h2 className="text-xl font-semibold text-accent">Platform Integrations</h2>
      {error && <p className="text-danger text-sm">{error}</p>}

      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-panel rounded-xl p-6 space-y-4 border border-gray-800">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">Lichess</h3>
            {lichess && (
              <span className="text-xs bg-accent/20 text-accent px-2 py-1 rounded">Connected</span>
            )}
          </div>
          {lichess ? (
            <>
              <p className="font-mono text-sm">{lichess.external_username}</p>
              <p className="text-xs text-gray-400">
                Last synced: {lichess.last_synced_at ? new Date(lichess.last_synced_at).toLocaleString() : "Never"}
              </p>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={lichess.sync_enabled}
                  onChange={() => toggleSync(lichess)}
                />
                Auto-sync every 30 min
              </label>
              <div className="flex gap-2">
                <button
                  onClick={() => triggerImport("lichess", true)}
                  className="flex-1 py-2 bg-accent text-white rounded text-sm"
                >
                  Import all games
                </button>
                <button
                  onClick={() => disconnect(lichess)}
                  className="px-3 py-2 text-danger border border-danger/40 rounded text-sm"
                >
                  Disconnect
                </button>
              </div>
            </>
          ) : (
            <button onClick={connectLichess} className="w-full py-2 bg-accent text-white rounded">
              Connect Lichess
            </button>
          )}
        </div>

        <div className="bg-panel rounded-xl p-6 space-y-4 border border-gray-800">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">Chess.com</h3>
            {chessdotcom && (
              <span className="text-xs bg-accent/20 text-accent px-2 py-1 rounded">Connected</span>
            )}
          </div>
          {chessdotcom ? (
            <>
              <p className="font-mono text-sm">{chessdotcom.external_username}</p>
              <p className="text-xs text-gray-400">
                Last synced: {chessdotcom.last_synced_at ? new Date(chessdotcom.last_synced_at).toLocaleString() : "Never"}
              </p>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={chessdotcom.sync_enabled}
                  onChange={() => toggleSync(chessdotcom)}
                />
                Auto-sync every 30 min
              </label>
              <div className="flex gap-2">
                <button
                  onClick={() => triggerImport("chessdotcom", true)}
                  className="flex-1 py-2 bg-accent text-white rounded text-sm"
                >
                  Import all games
                </button>
                <button
                  onClick={() => disconnect(chessdotcom)}
                  className="px-3 py-2 text-danger border border-danger/40 rounded text-sm"
                >
                  Disconnect
                </button>
              </div>
            </>
          ) : (
            <div className="space-y-2">
              <input
                className="w-full bg-surface border border-gray-700 rounded px-3 py-2 text-sm"
                placeholder="Chess.com username"
                value={chessUsername}
                onChange={(e) => setChessUsername(e.target.value)}
              />
              <button onClick={linkChess} className="w-full py-2 bg-accent text-white rounded">
                Link Account
              </button>
            </div>
          )}
        </div>
      </div>

      {activeJob && (
        <ImportStatus jobId={activeJob} token={token} onClose={() => setActiveJob(null)} />
      )}

      <SyncHistory token={token} />
    </div>
  );
}
