import { Chess, Square } from 'chess.js';
import { GameState, MovePayload } from '../types/chess.types';

export class MoveHandler {
  private game: Chess;

  constructor(fen?: string) {
    this.game = new Chess(fen);
  }

  /**
   * TECHNICAL: Validates and makes a move on the internal chess.js instance.
   *            Returns the new GameState if successful, or null if illegal.
   * PLAIN ENGLISH: Checks if the piece can legally move to the target square and executes it.
   */
  public makeMove(payload: MovePayload): GameState | null {
    try {
      const move = this.game.move({
        from: payload.from,
        to: payload.to,
        promotion: payload.promotion,
      });

      if (move) {
        return this.getGameState();
      }
    } catch {
      // Illegal move
    }
    return null;
  }

  /**
   * TECHNICAL: Returns list of legal destination squares for a given square.
   * PLAIN ENGLISH: Highlights all the valid places a specific piece can move to.
   */
  public getLegalMovesForSquare(square: Square): Square[] {
    const moves = this.game.moves({ square, verbose: true });
    return moves.map(m => m.to as Square);
  }

  /**
   * TECHNICAL: Returns list of all legal moves grouped by origin square.
   * PLAIN ENGLISH: Compiles a dictionary of all playable moves for the board.
   */
  public getLegalMoves(): Map<string, string[]> {
    const movesMap = new Map<string, string[]>();
    const moves = this.game.moves({ verbose: true });
    
    for (const move of moves) {
      const from = move.from;
      const to = move.to;
      const existing = movesMap.get(from) || [];
      existing.push(to);
      movesMap.set(from, existing);
    }
    
    return movesMap;
  }

  /**
   * TECHNICAL: Returns the complete current GameState details.
   * PLAIN ENGLISH: Fetches the active board position in FEN string and game results.
   */
  public getGameState(): GameState {
    let result: string | null = null;
    if (this.game.isGameOver()) {
      if (this.game.isCheckmate()) {
        result = this.game.turn() === 'w' ? 'black-wins' : 'white-wins';
      } else if (this.game.isDraw()) {
        result = 'draw';
      }
    }

    return {
      fen: this.game.fen(),
      history: this.game.history(),
      isGameOver: this.game.isGameOver(),
      result,
      turn: this.game.turn(),
    };
  }

  /**
   * TECHNICAL: Resets or loads a new position via FEN.
   * PLAIN ENGLISH: Loads a specific setup position onto the virtual board.
   */
  public loadPosition(fen: string): void {
    this.game.load(fen);
  }
}
