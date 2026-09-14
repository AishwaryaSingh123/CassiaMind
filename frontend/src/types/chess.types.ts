/**
 * TECHNICAL: Type definitions for core chess game state, moves, and game archives.
 * PLAIN ENGLISH: Data formats representing a chess position, move, and complete game record.
 */

export interface GameState {
  fen: string;
  history: string[];
  isGameOver: boolean;
  result: string | null;
  turn: 'w' | 'b';
}

export interface MovePayload {
  from: string;
  to: string;
  promotion?: string;
  san?: string;
}

export interface Game {
  id: string;
  pgn: string;
  white: string;
  black: string;
  result: string;
  date?: string;
  event?: string;
  moves?: string[];
  finalFen?: string;
}
