interface Props {
  caissaFields: string[];
  externalColumns: string[];
  mapping: Record<string, string>;
  onChange: (field: string, column: string) => void;
  onAutoDetect: () => void;
  detecting?: boolean;
}

export default function FieldMapper({
  caissaFields,
  externalColumns,
  mapping,
  onChange,
  onAutoDetect,
  detecting,
}: Props) {
  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h4 className="font-medium">Field Mapping</h4>
        <button
          onClick={onAutoDetect}
          disabled={detecting}
          className="text-sm text-accent hover:underline disabled:opacity-50"
        >
          {detecting ? "Detecting…" : "Detect automatically"}
        </button>
      </div>

      <div className="grid gap-3">
        {caissaFields.map((field) => (
          <div key={field} className="flex items-center gap-4">
            <span className="w-36 text-sm font-mono text-accent">{field}</span>
            <span className="text-gray-600">→</span>
            <select
              className="flex-1 bg-surface border border-gray-700 rounded px-3 py-2 text-sm"
              value={mapping[field] || ""}
              onChange={(e) => onChange(field, e.target.value)}
            >
              <option value="">— select column —</option>
              {externalColumns.map((col) => (
                <option key={col} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>
        ))}
      </div>
    </div>
  );
}
