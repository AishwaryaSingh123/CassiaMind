import { GazePoint } from './EyeTrackingController';

export class GazeHeatmap {
  private container: HTMLElement;

  constructor(container: HTMLElement) {
    this.container = container;
  }

  /**
   * TECHNICAL: Computes grid cell coordinate counts and plots a post-game CSS translucent overlay.
   * PLAIN ENGLISH: Highlights board sectors you stared at the longest in red, and others in yellow/green.
   */
  public render(history: GazePoint[]): void {
    this.clear();

    if (history.length === 0) return;

    // Create a 8x8 cell map overlay corresponding to the chessboard
    const overlay = document.createElement('div');
    overlay.className = 'absolute inset-0 grid grid-cols-8 grid-rows-8 pointer-events-none opacity-50 z-20';
    overlay.id = 'gaze-heatmap-overlay';

    // Calculate grid dimensions
    const rect = this.container.getBoundingClientRect();
    const cellWidth = rect.width / 8;
    const cellHeight = rect.height / 8;

    // Grid counters
    const gridScores = Array(8).fill(0).map(() => Array(8).fill(0));
    let maxScore = 0;

    for (const point of history) {
      // Offset relative to board container bounds
      const relX = point.x - rect.left;
      const relY = point.y - rect.top;

      if (relX >= 0 && relX < rect.width && relY >= 0 && relY < rect.height) {
        const col = Math.floor(relX / cellWidth);
        const row = Math.floor(relY / cellHeight);
        gridScores[row][col]++;
        if (gridScores[row][col] > maxScore) {
          maxScore = gridScores[row][col];
        }
      }
    }

    // Append cells with color weights
    for (let r = 0; r < 8; r++) {
      for (let c = 0; c < 8; c++) {
        const cell = document.createElement('div');
        const score = gridScores[r][c];
        
        if (score > 0 && maxScore > 0) {
          const ratio = score / maxScore;
          if (ratio > 0.7) {
            cell.className = 'bg-danger/60'; // Stared at heavily (red)
          } else if (ratio > 0.4) {
            cell.className = 'bg-warning/50'; // Moderate view (yellow)
          } else {
            cell.className = 'bg-success/40'; // Brief scan (green)
          }
        }
        overlay.appendChild(cell);
      }
    }

    this.container.appendChild(overlay);
  }

  public clear(): void {
    const existing = this.container.querySelector('#gaze-heatmap-overlay');
    if (existing) {
      existing.remove();
    }
  }
}
