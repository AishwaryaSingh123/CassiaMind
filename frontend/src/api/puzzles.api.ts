/**
 * TECHNICAL: API client for fetching personalized tactical puzzles generated from blind spots
 * and submitting solution move attempts in SAN notation.
 *
 * PLAIN ENGLISH: Fetches custom puzzles based on your personal weaknesses and checks your answers.
 */

import { safeFetch } from './client';

export interface Puzzle {
  puzzleId: string;
  fen: string;
  solutionSAN: string[];
  rating: number;
  theme: string;
}

export interface PuzzleResult {
  correct: boolean;
  explanation: string;
  newRating?: number;
}

/**
 * TECHNICAL: Retrieves N targeted tactics puzzles generated from user's recorded blind spot patterns.
 * PLAIN ENGLISH: Gets puzzles tailored specifically to help fix your worst mistakes.
 */
export async function getTargetedPuzzles(userId: string, count: number): Promise<Puzzle[]> {
  const result = await safeFetch<Puzzle[]>(
    `/api/puzzles/targeted?userId=${encodeURIComponent(userId)}&count=${count}`
  );

  if ('error' in result && result.error) {
    return [];
  }
  return result as Puzzle[];
}

/**
 * TECHNICAL: Submits a single move attempt (in SAN notation) for validation against the puzzle solution.
 * PLAIN ENGLISH: Submits your move for a puzzle to see if it is correct.
 */
export async function submitPuzzleSolution(puzzleId: string, move: string): Promise<PuzzleResult> {
  const result = await safeFetch<PuzzleResult>(`/api/puzzles/${encodeURIComponent(puzzleId)}/solve`, {
    method: 'POST',
    body: JSON.stringify({ moveSAN: move })
  });

  if ('error' in result && result.error) {
    return { correct: false, explanation: 'Error submitting solution.' };
  }
  return result as PuzzleResult;
}

/**
 * TECHNICAL: Fetches detailed puzzle metadata by puzzleId.
 * PLAIN ENGLISH: Retrieves a specific puzzle by its ID number.
 */
export async function getPuzzleById(puzzleId: string): Promise<Puzzle | null> {
  const result = await safeFetch<Puzzle>(`/api/puzzles/${encodeURIComponent(puzzleId)}`);

  if ('error' in result && result.error) {
    return null;
  }
  return result as Puzzle;
}
