import { useEffect, useState } from "react";
import Header from "./components/Layout/Header";
import Sidebar from "./components/Layout/Sidebar";
import ChessBoard from "./components/Board/ChessBoard";
import MoveList from "./components/Board/MoveList";
import BlunderPanel from "./components/Analysis/BlunderPanel";
import OpeningTree from "./components/Analysis/OpeningTree";
import AnalysisBoard from "./components/Analysis/AnalysisBoard";
import CoachingHub from "./components/Coaching/CoachingHub";
import PlatformConnect from "./components/Integrations/PlatformConnect";
import ConnectorWizard from "./components/DatabaseConnector/ConnectorWizard";
import PlayMenu from "./components/Board/PlayMenu";
import { SparringBot } from "./components/SparringBot";
import { useGameSocket } from "./hooks/useGameSocket";
import { useAuthStore } from "./store/authStore";
import { apiFetch } from "./lib/api";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export type View = "game" | "analysis" | "coaching" | "integrations" | "connectors" | "history" | "sparring";

function AuthForm() {
  const { setToken, setUser } = useAuthStore();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const endpoint = mode === "login" ? "/auth/login" : "/auth/register";
    const body = mode === "login" ? { username, password } : { username, email, password };
    const res = await fetch(`${API_URL}/api/v1${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) {
      try {
        const errData = await res.json();
        let errorMsg = "Authentication failed";
        if (errData.detail) {
          if (typeof errData.detail === "string") {
            errorMsg = errData.detail;
          } else if (Array.isArray(errData.detail) && errData.detail.length > 0) {
            errorMsg = errData.detail[0].msg;
          }
        }
        setError(errorMsg);
      } catch (e) {
        setError("Authentication failed");
      }
      return;
    }
    const data = await res.json();
    setToken(data.access_token);
    const me = await fetch(`${API_URL}/api/v1/auth/me`, {
      headers: { Authorization: `Bearer ${data.access_token}` },
    });
    if (!me.ok) {
      setError("Failed to fetch user profile");
      return;
    }
    setUser(await me.json());
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-surface">
      <form onSubmit={submit} className="bg-panel p-8 rounded-xl w-full max-w-md space-y-4">
        <h1 className="text-2xl font-bold text-accent">CaissaMinds</h1>
        <p className="text-gray-400 text-sm">AI-powered chess coaching platform</p>
        {mode === "register" && (
          <input
            className="w-full bg-surface border border-gray-700 rounded px-3 py-2"
            placeholder="Email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        )}
        <input
          className="w-full bg-surface border border-gray-700 rounded px-3 py-2"
          placeholder="Username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />
        <input
          className="w-full bg-surface border border-gray-700 rounded px-3 py-2"
          placeholder="Password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        {error && <p className="text-danger text-sm">{error}</p>}
        <button type="submit" className="w-full bg-accent text-white py-2 rounded font-medium">
          {mode === "login" ? "Sign In" : "Register"}
        </button>
        <button
          type="button"
          className="text-sm text-gray-400 hover:text-white"
          onClick={() => setMode(mode === "login" ? "register" : "login")}
        >
          {mode === "login" ? "Need an account? Register" : "Have an account? Sign in"}
        </button>
      </form>
    </div>
  );
}

function GameHistory({ token }: { token: string }) {
  const [games, setGames] = useState<Array<{ id: string; result: string; source_platform: string; played_at: string }>>([]);

  useEffect(() => {
    apiFetch("/games", token).then(setGames).catch(console.error);
  }, [token]);

  return (
    <div className="bg-panel rounded-xl p-6 border border-gray-800">
      <h2 className="text-xl font-semibold text-accent mb-4">Unified Game Ledger</h2>
      {games.length === 0 ? (
        <p className="text-gray-400">No games yet.</p>
      ) : (
        <div className="space-y-2">
          {games.map((g) => (
            <div key={g.id} className="flex justify-between text-sm border-b border-gray-800 pb-2">
              <span className="font-mono text-xs text-gray-400">{g.source_platform}</span>
              <span>{g.result}</span>
              <span className="text-gray-500">{new Date(g.played_at).toLocaleDateString()}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function App() {
  const { token, user } = useAuthStore();
  const [roomId, setRoomId] = useState("lobby-1");
  const [view, setView] = useState<View>("game");
  const { gameState, sendMove, resign } = useGameSocket(roomId, token);

  useEffect(() => {
    const hash = window.location.hash.replace("#", "") as View;
    if (["game", "analysis", "coaching", "integrations", "connectors", "history", "sparring"].includes(hash)) {
      setView(hash);
    }
    if (window.location.pathname.includes("settings/integrations")) {
      setView("integrations");
    }
  }, []);

  const navigate = (v: View) => {
    setView(v);
    window.location.hash = v;
  };

  if (!token || !user) return <AuthForm />;

  const playerColor =
    gameState.whiteId === user.id ? "white" : gameState.blackId === user.id ? "black" : "white";

  return (
    <div className="min-h-screen flex flex-col">
      <Header roomId={roomId} onRoomChange={setRoomId} />
      <div className="flex flex-1">
        <Sidebar view={view} onNavigate={navigate} />
        <main className="flex-1 p-6">
          {view === "integrations" && <PlatformConnect token={token} />}
          {view === "connectors" && <ConnectorWizard token={token} />}
          {view === "history" && <GameHistory token={token} />}
          {view === "analysis" && <AnalysisBoard />}
          {view === "coaching" && <CoachingHub />}
          {view === "sparring" && (
            <div style={{ display: "flex", gap: "1.5rem", alignItems: "flex-start" }}>
              <div style={{ flex: 1 }}>
                <ChessBoard
                  fen={gameState.fen}
                  orientation={playerColor}
                  onMove={sendMove}
                  lastMove={gameState.lastMove}
                  blunderSquares={gameState.blunderSquares}
                  disabled={gameState.gameOver || gameState.turn !== playerColor}
                />
                <MoveList pgn={gameState.pgn} />
              </div>
              <SparringBot
                fen={gameState.fen}
                token={token}
                onMove={(uci) => sendMove(uci)}
                isActive={!gameState.gameOver && gameState.turn === playerColor}
              />
            </div>
          )}
          {view === "game" && (
            <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
              <div className="xl:col-span-1 space-y-4">
                <ChessBoard
                  fen={gameState.fen}
                  orientation={playerColor}
                  onMove={sendMove}
                  lastMove={gameState.lastMove}
                  blunderSquares={gameState.blunderSquares}
                  disabled={gameState.gameOver || gameState.turn !== playerColor}
                />
                <MoveList pgn={gameState.pgn} />
                {!gameState.gameOver && (
                  <button
                    onClick={resign}
                    className="w-full py-2 bg-danger/20 text-danger rounded border border-danger/40 hover:bg-danger/30"
                  >
                    Resign
                  </button>
                )}
              </div>
              <div className="xl:col-span-2 space-y-4">
                {gameState.gameOver && gameState.gameId && (
                  <>
                    <BlunderPanel gameId={gameState.gameId} token={token} />
                    <OpeningTree
                      fen="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
                      token={token}
                      onMoveSelect={(uci) => sendMove(uci)}
                    />
                  </>
                )}
                {!gameState.gameOver && (
                  <PlayMenu 
                    onPlayHuman={() => {
                      // Just re-use the current room or generate a new random room
                      const newRoom = `room-${Math.random().toString(36).substring(7)}`;
                      setRoomId(newRoom);
                    }}
                    onPlayBot={() => navigate("sparring")}
                  />
                )}
                {gameState.gameOver && (
                  <button
                    onClick={() => navigate("analysis")}
                    className="w-full mt-4 py-3 bg-blue-600 text-white rounded-lg font-bold hover:bg-blue-500"
                  >
                    Go to Analysis Board
                  </button>
                )}
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
