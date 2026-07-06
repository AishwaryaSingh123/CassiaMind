export interface Clocks {
  white: number;
  black: number;
}

export interface GameState {
  fen: string;
  pgn: string;
  turn: "white" | "black";
  clocks: Clocks;
  gameOver: boolean;
  gameId: string | null;
  winner: string | null;
  reason: string | null;
  whiteId: string | null;
  blackId: string | null;
  lastMove: { from: string; to: string } | null;
  blunderSquares: string[];
  error: string | null;
}

export const initialGameState: GameState = {
  fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
  pgn: "",
  turn: "white",
  clocks: { white: 600000, black: 600000 },
  gameOver: false,
  gameId: null,
  winner: null,
  reason: null,
  whiteId: null,
  blackId: null,
  lastMove: null,
  blunderSquares: [],
  error: null,
};

export type GameAction =
  | { type: "STATE"; fen: string; pgn: string; turn: "white" | "black"; clocks: Clocks; white_id?: string | null; black_id?: string | null }
  | { type: "GAME_OVER"; reason: string; winner: string; game_id?: string }
  | { type: "ERROR"; message: string }
  | { type: "SET_BLUNDERS"; squares: string[] }
  | { type: "RESET" };

export function gameReducer(state: GameState, action: GameAction): GameState {
  switch (action.type) {
    case "STATE":
      return {
        ...state,
        fen: action.fen,
        pgn: action.pgn,
        turn: action.turn,
        clocks: action.clocks,
        whiteId: action.white_id !== undefined ? action.white_id : state.whiteId,
        blackId: action.black_id !== undefined ? action.black_id : state.blackId,
        error: null,
      };
    case "GAME_OVER":
      return {
        ...state,
        gameOver: true,
        reason: action.reason,
        winner: action.winner,
        gameId: action.game_id ?? state.gameId,
      };
    case "ERROR":
      return { ...state, error: action.message };
    case "SET_BLUNDERS":
      return { ...state, blunderSquares: action.squares };
    case "RESET":
      return initialGameState;
    default:
      return state;
  }
}
