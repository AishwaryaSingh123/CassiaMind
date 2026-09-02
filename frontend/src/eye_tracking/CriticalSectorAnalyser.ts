import { GazePoint } from './EyeTrackingController';

export interface SectorFocusResult {
  square: string;
  focusTimeMs: number;
  visited: boolean;
}

export class CriticalSectorAnalyser {
  private container: HTMLElement;

  constructor(container: HTMLElement) {
    this.container = container;
  }

  /**
   * TECHNICAL: Maps board algebraic squares to DOM client boundary boxes and matches coordinate sets.
   * PLAIN ENGLISH: Analyzes if you looked at key squares (like where the check threat is coming from).
   */
  public analyzeSquareFocus(
    square: string,
    history: GazePoint[],
    sampleIntervalMs = 100 // WebGazer polling speed approximation
  ): SectorFocusResult {
    const rect = this.container.getBoundingClientRect();
    const cellWidth = rect.width / 8;
    const cellHeight = rect.height / 8;

    // Convert algebraic notation (e.g. "e4") to col/row
    const colMap: { [key: string]: number } = { a: 0, b: 1, c: 2, d: 3, e: 4, f: 5, g: 6, h: 7 };
    const file = square.charAt(0);
    const rank = parseInt(square.charAt(1));

    const col = colMap[file];
    const row = 8 - rank; // Chessground rows start at rank 8 from top

    if (col === undefined || isNaN(row) || row < 0 || row > 7) {
      return { square, focusTimeMs: 0, visited: false };
    }

    // Square boundary coordinates
    const targetLeft = rect.left + col * cellWidth;
    const targetRight = targetLeft + cellWidth;
    const targetTop = rect.top + row * cellHeight;
    const targetBottom = targetTop + cellHeight;

    let hitsCount = 0;

    for (const point of history) {
      if (
        point.x >= targetLeft &&
        point.x <= targetRight &&
        point.y >= targetTop &&
        point.y <= targetBottom
      ) {
        hitsCount++;
      }
    }

    const focusTimeMs = hitsCount * sampleIntervalMs;

    return {
      square,
      focusTimeMs,
      visited: hitsCount > 0,
    };
  }
}
