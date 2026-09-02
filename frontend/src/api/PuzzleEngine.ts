export interface Puzzle {
  id: string;
  fen: string;
  solution: string[]; // SAN moves
  description: string;
  difficulty: number;
}

export class PuzzleEngine {
  private activePuzzle: Puzzle | null = null;
  private currentMoveIndex = 0;
  private rating = 1500;

  private mockPuzzles: Puzzle[] = [
    {
      id: 'puz-101',
      fen: 'r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4',
      solution: ['Nxe5', 'd5'],
      description: 'Find the tactical double strike tactic.',
      difficulty: 1400,
    },
    {
      id: 'puz-102',
      fen: 'r1bqk2r/pppp1ppp/2n2n2/4p3/1bB1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5',
      solution: ['O-O', 'O-O'],
      description: 'Establish standard opening safety.',
      difficulty: 1200,
    },
  ];

  /**
   * TECHNICAL: Fetches a puzzle within the user's rating window.
   * PLAIN ENGLISH: Selects a puzzle that is a good match for your current chess rating.
   */
  public fetchTargetPuzzle(): Puzzle | null {
    const candidate = this.mockPuzzles.find(
      p => Math.abs(p.difficulty - this.rating) <= 300
    );
    this.activePuzzle = candidate || this.mockPuzzles[0];
    this.currentMoveIndex = 0;
    return this.activePuzzle;
  }

  /**
   * TECHNICAL: Validates move against current index in solution array. Updates rating dynamically.
   * PLAIN ENGLISH: Checks if the move you made matches the puzzle's target solution.
   */
  public submitAttempt(moveSan: string): { correct: boolean; complete: boolean; newRating: number } {
    if (!this.activePuzzle) {
      return { correct: false, complete: false, newRating: this.rating };
    }

    const targetMove = this.activePuzzle.solution[this.currentMoveIndex];
    const isCorrect = moveSan.toLowerCase() === targetMove.toLowerCase();

    if (isCorrect) {
      this.currentMoveIndex++;
      const complete = this.currentMoveIndex === this.activePuzzle.solution.length;
      if (complete) {
        this.rating += 15; // solved reward
      }
      return { correct: true, complete, newRating: this.rating };
    } else {
      this.rating = Math.max(1000, this.rating - 10); // penalty
      return { correct: false, complete: false, newRating: this.rating };
    }
  }

  public getRating(): number {
    return this.rating;
  }
}
