import type { View } from "../../App";

interface Props {
  view: View;
  onNavigate: (view: View) => void;
}

export default function Sidebar({ view, onNavigate }: Props) {
  const items: { id: View; label: string }[] = [
    { id: "game", label: "Live Game" },
    { id: "analysis", label: "Analysis Board" },
    { id: "coaching", label: "AI Coaching Hub" },
    { id: "integrations", label: "Integrations" },
    { id: "connectors", label: "DB Connector" },
    { id: "history", label: "Game History" },
  ];

  return (
    <aside className="w-56 bg-panel border-r border-gray-800 p-4 hidden lg:block">
      <nav className="space-y-2 text-sm">
        {items.map((item) => (
          <button
            key={item.id}
            onClick={() => onNavigate(item.id)}
            className={`block w-full text-left px-3 py-2 rounded ${
              view === item.id
                ? "bg-accent/20 text-accent"
                : "text-gray-400 hover:text-white hover:bg-surface"
            }`}
          >
            {item.label}
          </button>
        ))}
      </nav>
    </aside>
  );
}
