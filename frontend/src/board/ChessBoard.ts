import { Chessground } from 'chessground';
import { Api } from 'chessground/api';
import { Config } from 'chessground/config';
import { MoveHandler } from './MoveHandler';
import { Key } from 'chessground/types';

export class ChessBoard {
  private cgApi: Api | null = null;
  private moveHandler: MoveHandler;
  private container: HTMLElement;

  constructor(container: HTMLElement, fen?: string) {
    this.container = container;
    this.moveHandler = new MoveHandler(fen);
    this.initBoard();
  }

  /**
   * TECHNICAL: Instantiates Chessground on target DOM element and binds event listeners.
   * PLAIN ENGLISH: Draws the visual chess board on screen and sets up mouse drag click events.
   */
  private initBoard(): void {
    const gameState = this.moveHandler.getGameState();
    const config: Config = {
      fen: gameState.fen,
      turnColor: gameState.turn === 'w' ? 'white' : 'black',
      movable: {
        color: gameState.turn === 'w' ? 'white' : 'black',
        free: false,
        dests: this.getDests() as Map<Key, Key[]>,
      },
      events: {
        move: (from, to) => this.handleMove(from as string, to as string),
      },
    };

    this.cgApi = Chessground(this.container, config);
  }


  /**
   * TECHNICAL: Maps move handler's legal moves to Chessground's destination mapping configuration.
   * PLAIN ENGLISH: Finds which squares are safe for pieces to be dragged to.
   */
  private getDests(): Map<string, string[]> {
    const destsMap = new Map<string, string[]>();
    const legalMoves = this.moveHandler.getLegalMoves();
    
    legalMoves.forEach((toSquares, fromSquare) => {
      destsMap.set(fromSquare, toSquares);
    });

    return destsMap;
  }

  /**
   * TECHNICAL: Fired on user chessground move drop. Synchronizes move with moveHandler.
   * PLAIN ENGLISH: Executed when a player drops a piece. Validates and records it in game history.
   */
  private handleMove(from: string, to: string): void {
    const nextState = this.moveHandler.makeMove({
      from,
      to,
      promotion: 'q', // default auto promotion to Queen for static testing
    });

    if (nextState) {
      this.syncCgState();
    } else {
      // Revert illegal moves visually
      this.syncCgState();
    }
  }

  /**
   * TECHNICAL: Synchronizes chessground visual states with internal chess.js moveHandler.
   * PLAIN ENGLISH: Redraws pieces and markers to match the current virtual game position.
   */
  private syncCgState(): void {
    if (!this.cgApi) return;
    
    const gameState = this.moveHandler.getGameState();
    this.cgApi.set({
      fen: gameState.fen,
      turnColor: gameState.turn === 'w' ? 'white' : 'black',
      movable: {
        color: gameState.turn === 'w' ? 'white' : 'black',
        dests: this.getDests() as Map<Key, Key[]>,
      },
    });
  }

  /**
   * TECHNICAL: Loads a position from FEN and updates UI.
   * PLAIN ENGLISH: Sets up the board matching a FEN string position arrangement.
   */
  public setPosition(fen: string): void {
    this.moveHandler.loadPosition(fen);
    this.syncCgState();
  }

  /**
   * TECHNICAL: Returns current FEN string.
   * PLAIN ENGLISH: Gets the current positions string.
   */
  public getFen(): string {
    return this.moveHandler.getGameState().fen;
  }
}
