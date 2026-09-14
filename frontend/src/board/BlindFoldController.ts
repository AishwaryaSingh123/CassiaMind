/**
 * TECHNICAL: Controller class for managing blindfold chess training mode, voice-to-SAN speech parsing,
 * temporary position reveals, and audio narration text generation.
 *
 * PLAIN ENGLISH: Handles blindfold chess mode where pieces are hidden, allowing players to play by voice
 * or memory and peek at the board temporarily.
 */

type BlindFoldListener = (active: boolean, temporaryReveal: boolean) => void;

export class BlindFoldController {
  private active: boolean = false;
  private temporaryReveal: boolean = false;
  private revealTimeoutId: number | null = null;
  private listeners: Set<BlindFoldListener> = new Set();

  /**
   * TECHNICAL: Enables blindfold mode, emitting visibility events to subscribers.
   * PLAIN ENGLISH: Turns on blindfold mode (hides pieces).
   */
  public enable(): void {
    this.active = true;
    this.temporaryReveal = false;
    if (this.revealTimeoutId !== null) {
      window.clearTimeout(this.revealTimeoutId);
      this.revealTimeoutId = null;
    }
    this.notifyListeners();
  }

  /**
   * TECHNICAL: Disables blindfold mode and resets reveal timers.
   * PLAIN ENGLISH: Turns off blindfold mode (shows pieces normally).
   */
  public disable(): void {
    this.active = false;
    this.temporaryReveal = false;
    if (this.revealTimeoutId !== null) {
      window.clearTimeout(this.revealTimeoutId);
      this.revealTimeoutId = null;
    }
    this.notifyListeners();
  }

  /**
   * TECHNICAL: Returns whether blindfold mode is currently active.
   * PLAIN ENGLISH: Tells you if blindfold mode is turned on.
   */
  public isActive(): boolean {
    return this.active && !this.temporaryReveal;
  }

  /**
   * TECHNICAL: Temporarily reveals board pieces for durationMs milliseconds before re-hiding.
   * PLAIN ENGLISH: Briefly shows the board pieces so you can double check your memory.
   */
  public revealTemporarily(durationMs: number): void {
    if (!this.active) {
      return;
    }
    this.temporaryReveal = true;
    this.notifyListeners();

    if (this.revealTimeoutId !== null) {
      window.clearTimeout(this.revealTimeoutId);
    }

    this.revealTimeoutId = window.setTimeout(() => {
      this.temporaryReveal = false;
      this.revealTimeoutId = null;
      this.notifyListeners();
    }, durationMs);
  }

  /**
   * TECHNICAL: Converts spoken English move descriptions (e.g. "knight to f3", "pawn to e4") to SAN format.
   * PLAIN ENGLISH: Converts spoken words into chess notation.
   */
  public parseVoiceInput(transcript: string): string | null {
    if (!transcript || typeof transcript !== 'string') {
      return null;
    }

    const clean = transcript.trim().toLowerCase();

    // Castling
    if (clean.includes('castle kingside') || clean.includes('short castle')) {
      return 'O-O';
    }
    if (clean.includes('castle queenside') || clean.includes('long castle')) {
      return 'O-O-O';
    }

    // Piece mapping
    const pieceMap: Record<string, string> = {
      knight: 'N',
      night: 'N',
      bishop: 'B',
      rook: 'R',
      rock: 'R',
      queen: 'Q',
      king: 'K',
      pawn: ''
    };

    // Regex matching "knight to f3", "knight takes f3", "e4", "nf3"
    const match = clean.match(/(pawn|knight|night|bishop|rook|rock|queen|king)?\s*(takes|to|x)?\s*([a-h][1-8])/i);
    if (!match) {
      return null;
    }

    const [, pieceWord, action, square] = match;
    const piecePrefix = pieceWord ? pieceMap[pieceWord.toLowerCase()] ?? '' : '';
    const isTakes = action === 'takes' || action === 'x';

    if (piecePrefix === '' && isTakes) {
      // Pawn capture like "e takes d5" -> "exd5"
      const fileMatch = clean.match(/([a-h])\s*takes\s*([a-h][1-8])/i);
      if (fileMatch) {
        return `${fileMatch[1]}x${fileMatch[2]}`;
      }
    }

    const captureSymbol = isTakes ? 'x' : '';
    return `${piecePrefix}${captureSymbol}${square.toLowerCase()}`;
  }

  /**
   * TECHNICAL: Formats the last N moves into plain English audio narration text.
   * PLAIN ENGLISH: Reads out the last few moves in natural English.
   */
  public narratePosition(moves: string[]): string {
    if (!moves || moves.length === 0) {
      return 'No moves have been played yet.';
    }

    const recentMoves = moves.slice(-3);
    const startIndex = moves.length - recentMoves.length;

    const descriptions = recentMoves.map((move, idx) => {
      const globalIdx = startIndex + idx;
      const player = globalIdx % 2 === 0 ? 'White' : 'Black';
      const actionDesc = this.moveToString(move);
      return `${player} played ${actionDesc}.`;
    });

    return descriptions.join(' ');
  }

  /**
   * Alias for misspelled method name requirement.
   */
  public naratePosition(moves: string[]): string {
    return this.narratePosition(moves);
  }

  public subscribe(listener: BlindFoldListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  private notifyListeners(): void {
    this.listeners.forEach((listener) => listener(this.active, this.temporaryReveal));
  }

  private moveToString(move: string): string {
    if (move === 'O-O') return 'castles kingside';
    if (move === 'O-O-O') return 'castles queenside';

    const pieceNames: Record<string, string> = {
      N: 'Knight',
      B: 'Bishop',
      R: 'Rook',
      Q: 'Queen',
      K: 'King'
    };

    const firstChar = move.charAt(0);
    const isPiece = pieceNames[firstChar] !== undefined;
    const piece = isPiece ? pieceNames[firstChar] : 'Pawn';
    const square = move.slice(-2);

    return `${piece} to ${square}`;
  }
}
