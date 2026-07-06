import { useState } from "react";
import { apiFetch } from "../../lib/api";
import ConnectionTest from "./ConnectionTest";
import FieldMapper from "./FieldMapper";

interface Props {
  token: string;
  onComplete?: () => void;
}

const DB_TYPES = [
  { id: "postgresql", label: "PostgreSQL", desc: "Standard Postgres connection" },
  { id: "supabase", label: "Supabase", desc: "Postgres-compatible Supabase URL" },
  { id: "planetscale", label: "PlanetScale", desc: "MySQL-compatible (use Postgres mode)" },
  { id: "mongodb", label: "MongoDB", desc: "MongoDB connection string" },
];

const CAISSA_FIELDS = ["pgn", "white_username", "black_username", "result", "played_at", "external_id", "time_control"];

export default function ConnectorWizard({ token, onComplete }: Props) {
  const [step, setStep] = useState(0);
  const [dbType, setDbType] = useState("postgresql");
  const [label, setLabel] = useState("");
  const [connStr, setConnStr] = useState("");
  const [tableName, setTableName] = useState("games");
  const [testResult, setTestResult] = useState<{ ok: boolean; latency_ms: number; sample_rows: Record<string, unknown>[] } | null>(null);
  const [testing, setTesting] = useState(false);
  const [mapping, setMapping] = useState<Record<string, string>>({});
  const [columns, setColumns] = useState<string[]>([]);
  const [detecting, setDetecting] = useState(false);
  const [saving, setSaving] = useState(false);

  const runTest = async () => {
    setTesting(true);
    try {
      const result = await apiFetch("/connectors/test", token, {
        method: "POST",
        body: JSON.stringify({ db_type: dbType, connection_string: connStr, table_name: tableName }),
      });
      setTestResult(result);
      if (result.sample_rows?.length) {
        setColumns(Object.keys(result.sample_rows[0]));
      }
      setStep(2);
    } catch {
      setTestResult({ ok: false, latency_ms: 0, sample_rows: [] });
    } finally {
      setTesting(false);
    }
  };

  const autoDetect = async () => {
    setDetecting(true);
    try {
      const result = await apiFetch("/connectors/suggest-mapping", token, {
        method: "POST",
        body: JSON.stringify({ sample_rows: testResult?.sample_rows || [], columns }),
      });
      setMapping(result.suggested_columns || {});
    } finally {
      setDetecting(false);
    }
  };

  const save = async () => {
    setSaving(true);
    try {
      await apiFetch("/connectors", token, {
        method: "POST",
        body: JSON.stringify({
          label: label || "External DB",
          db_type: dbType,
          connection_string: connStr,
          field_mapping: { table_name: tableName, columns: mapping },
        }),
      });
      onComplete?.();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-panel rounded-xl p-6 border border-gray-800 space-y-6">
      <h2 className="text-xl font-semibold text-accent">External Database Connector</h2>

      <div className="flex gap-2 text-xs">
        {["Type", "Connection", "Test", "Mapping"].map((s, i) => (
          <span key={s} className={i <= step ? "text-accent" : "text-gray-600"}>
            {i + 1}. {s}
          </span>
        ))}
      </div>

      {step === 0 && (
        <div className="grid sm:grid-cols-2 gap-3">
          {DB_TYPES.map((t) => (
            <button
              key={t.id}
              onClick={() => { setDbType(t.id); setStep(1); }}
              className={`p-4 rounded-lg border text-left ${
                dbType === t.id ? "border-accent bg-accent/10" : "border-gray-700 hover:border-gray-500"
              }`}
            >
              <p className="font-medium">{t.label}</p>
              <p className="text-xs text-gray-400 mt-1">{t.desc}</p>
            </button>
          ))}
        </div>
      )}

      {step === 1 && (
        <div className="space-y-4">
          <input
            className="w-full bg-surface border border-gray-700 rounded px-3 py-2"
            placeholder="Label (e.g. My Supabase Chess Tracker)"
            value={label}
            onChange={(e) => setLabel(e.target.value)}
          />
          <input
            className="w-full bg-surface border border-gray-700 rounded px-3 py-2 font-mono text-sm"
            placeholder="Connection string"
            type="password"
            value={connStr}
            onChange={(e) => setConnStr(e.target.value)}
          />
          <input
            className="w-full bg-surface border border-gray-700 rounded px-3 py-2 font-mono text-sm"
            placeholder="Table / collection name"
            value={tableName}
            onChange={(e) => setTableName(e.target.value)}
          />
          <button onClick={runTest} disabled={!connStr} className="py-2 px-4 bg-accent text-white rounded">
            Test Connection
          </button>
        </div>
      )}

      {step === 2 && (
        <div className="space-y-4">
          <ConnectionTest
            ok={testResult?.ok ?? false}
            latencyMs={testResult?.latency_ms ?? 0}
            sampleRows={testResult?.sample_rows ?? []}
            loading={testing}
          />
          {testResult?.ok && (
            <button onClick={() => setStep(3)} className="py-2 px-4 bg-accent text-white rounded">
              Continue to Mapping
            </button>
          )}
        </div>
      )}

      {step === 3 && (
        <div className="space-y-4">
          <FieldMapper
            caissaFields={CAISSA_FIELDS}
            externalColumns={columns}
            mapping={mapping}
            onChange={(field, col) => setMapping((m) => ({ ...m, [field]: col }))}
            onAutoDetect={autoDetect}
            detecting={detecting}
          />
          <button
            onClick={save}
            disabled={!mapping.pgn || saving}
            className="py-2 px-4 bg-accent text-white rounded disabled:opacity-50"
          >
            {saving ? "Saving…" : "Save Connector"}
          </button>
        </div>
      )}
    </div>
  );
}
