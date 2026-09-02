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
