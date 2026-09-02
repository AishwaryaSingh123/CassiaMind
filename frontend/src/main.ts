import { ChessBoard } from './board/ChessBoard';
import 'chessground/assets/chessground.base.css';
import 'chessground/assets/chessground.brown.css';

document.addEventListener('DOMContentLoaded', () => {
  // 1. Live Game Board mount
  const liveBoardContainer = document.getElementById('live-board');
  if (liveBoardContainer) {
    liveBoardContainer.innerHTML = ''; // Clear placeholder text
    new ChessBoard(liveBoardContainer, 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3');
  }

  // 2. Analysis Board mount
  const analysisBoardContainer = document.getElementById('analysis-board-container');
  if (analysisBoardContainer) {
    analysisBoardContainer.innerHTML = ''; // Clear placeholder text
    new ChessBoard(analysisBoardContainer); // Standard starting FEN
  }

  // 3. Game Review Board mount
  const reviewBoardContainer = document.getElementById('review-board');
  if (reviewBoardContainer) {
    reviewBoardContainer.innerHTML = ''; // Clear placeholder text
    new ChessBoard(reviewBoardContainer, 'r1bqkbnr/pppp1ppp/2n5/4p3/4P3/5N2/PPPP1PPP/RNBQKB1R w KQkq - 2 3');
  }
});
