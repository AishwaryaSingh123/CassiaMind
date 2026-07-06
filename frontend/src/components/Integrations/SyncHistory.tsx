import { useEffect, useState } from "react";
import { apiFetch, type ImportJob } from "../../lib/api";

interface Props {
  token: string;
}

export default function SyncHistory({ token }: Props) {
  const [jobs, setJobs] = useState<ImportJob[]>([]);

  useEffect(() => {
    apiFetch("/import/jobs", token).then(setJobs).catch(console.error);
  }, [token]);

  return (
    <div className="bg-panel rounded-xl p-6 border border-gray-800">
      <h3 className="font-semibold mb-4">Sync History</h3>
      {jobs.length === 0 ? (
        <p className="text-gray-400 text-sm">No imports yet.</p>
      ) : (
        <div className="space-y-2">
          {jobs.map((job) => (
            <div
              key={job.id}
              className="flex items-center justify-between text-sm border-b border-gray-800 pb-2"
            >
              <div>
                <span className="font-mono text-accent">{job.source}</span>
                <span className="text-gray-500 ml-2">
                  {new Date(job.started_at).toLocaleString()}
                </span>
              </div>
              <div className="flex items-center gap-3">
                <span
                  className={
                    job.status === "completed"
                      ? "text-accent"
                      : job.status === "failed"
                      ? "text-danger"
                      : "text-yellow-400"
                  }
                >
                  {job.status}
                </span>
                <span className="text-gray-400 font-mono text-xs">
                  +{job.games_imported} / {job.games_found}
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
