import { useAuthStore } from "../../store/authStore";

interface Props {
  roomId: string;
  onRoomChange: (id: string) => void;
}

export default function Header({ roomId, onRoomChange }: Props) {
  const { user, logout } = useAuthStore();

  return (
    <header className="bg-panel border-b border-gray-800 px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-4">
        <h1 className="text-xl font-bold text-accent">CaissaMinds</h1>
        <div className="flex items-center gap-2">
          <label className="text-sm text-gray-400">Room</label>
          <input
            className="bg-surface border border-gray-700 rounded px-2 py-1 text-sm font-mono w-32"
            value={roomId}
            onChange={(e) => onRoomChange(e.target.value)}
          />
        </div>
      </div>
      <div className="flex items-center gap-4">
        {user && (
          <span className="text-sm">
            {user.username} <span className="text-accent font-mono">{user.elo_rating}</span>
          </span>
        )}
        <button onClick={logout} className="text-sm text-gray-400 hover:text-white">
          Logout
        </button>
      </div>
    </header>
  );
}
