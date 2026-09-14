/**
 * TECHNICAL: Component for validating and rendering move history formatted strictly in
 * Standard Algebraic Notation (SAN), rejecting long algebraic notation (e.g. e2e4).
 *
 * PLAIN ENGLISH: Displays chess move history like "1. e4 e5  2. Nf3 Nc6" and makes sure
 * moves use standard chess notation (SAN) instead of raw coordinate pairs.
 */

// Regex matching standard SAN moves (e.g. e4, Nf3, Nxd5, e8=Q, O-O, O-O-O, Qh4+)
const SAN_REGEX = /^(?:[PNBRQK]?[a-h]?[1-8]?x?[a-h][1-8](?:=[NBRQ])?|O-O(?:-O)?)[+#]?$/;

// Regex matching long algebraic notation (e.g. e2e4, e2-e4, g1f3) which must be rejected
const LONG_ALGEBRAIC_REGEX = /^[a-h][1-8]-?[a-h][1-8][qrbn]?$/i;

/**
 * TECHNICAL: Returns true if the provided move string strictly satisfies SAN format rules.
 * PLAIN ENGLISH: Checks if a move is written in standard chess notation.
 */
export function parseSAN(move: string): boolean {
  if (!move || typeof move !== 'string') {
    return false;
  }
  if (LONG_ALGEBRAIC_REGEX.test(move.trim())) {
    return false;
  }
  return SAN_REGEX.test(move.trim());
}

/**
 * TECHNICAL: Validates SAN array and groups moves into move-number paired strings (e.g. '1. e4 e5').
 * Throws TypeError if any move is not valid SAN or uses long algebraic notation.
 * PLAIN ENGLISH: Pairs White and Black moves together into formatted text lines.
 */
export function formatMoveList(moves: string[]): string[] {
  const formatted: string[] = [];

  for (let i = 0; i < moves.length; i += 2) {
    const whiteMove = moves[i];
    const blackMove = moves[i + 1];

    if (!parseSAN(whiteMove)) {
      throw new TypeError(`Invalid SAN move at index ${i}: "${whiteMove}". Long algebraic notation is not allowed.`);
    }

    let pairStr = `${Math.floor(i / 2) + 1}. ${whiteMove}`;

    if (blackMove !== undefined) {
      if (!parseSAN(blackMove)) {
        throw new TypeError(`Invalid SAN move at index ${i + 1}: "${blackMove}". Long algebraic notation is not allowed.`);
      }
      pairStr += ` ${blackMove}`;
    }

    formatted.push(pairStr);
  }

  return formatted;
}

/**
 * TECHNICAL: Renders the move history as an HTML snippet with highlighted active move.
 * PLAIN ENGLISH: Generates HTML to show moves on screen with the active move highlighted.
 */
export function renderNotation(moves: string[], currentIndex: number): string {
  if (!moves || moves.length === 0) {
    return '<div class="text-text-muted text-sm italic">No moves played yet</div>';
  }

  const itemsHtml: string[] = [];

  for (let i = 0; i < moves.length; i++) {
    const move = moves[i];
    if (!parseSAN(move)) {
      throw new TypeError(`Invalid SAN move at index ${i}: "${move}". Long algebraic notation is not allowed.`);
    }

    const moveNum = Math.floor(i / 2) + 1;
    const isWhite = i % 2 === 0;
    const isSelected = i === currentIndex;

    const highlightClass = isSelected ? 'bg-accent-gold/20 text-accent-gold font-bold px-1 rounded' : 'hover:bg-bg-tertiary px-1 rounded cursor-pointer';

    if (isWhite) {
      itemsHtml.push(`<span class="text-text-muted text-xs mr-1">${moveNum}.</span><span class="${highlightClass}" data-move-index="${i}">${move}</span>`);
    } else {
      itemsHtml.push(`<span class="${highlightClass} mr-3" data-move-index="${i}">${move}</span>`);
    }
  }

  return `<div class="font-mono text-sm leading-relaxed">${itemsHtml.join(' ')}</div>`;
}
