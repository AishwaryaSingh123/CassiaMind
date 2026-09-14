/**
 * TECHNICAL: API client for chess intelligence services including Stockfish engine lines,
 * Maia human-like move predictions, Syzygy tablebases, and opening book lookups.
 *
 * PLAIN ENGLISH: Fetches computer analysis, master opening moves, and endgame database answers.
 */

import { safeFetch } from './client';

export interface EngineLine {
  depth: number;
  cp: number;
  mate: number | null;
  pv: string[];
}

export interface TablebaseResult {
  category: string;
  moves: Array<{ san: string; dtz: number; wdl: number }>;
}

export interface OpeningInfo {
  eco: string;
  name: string;
  numGames: number;
}

/**
 * TECHNICAL: Queries Stockfish engine evaluation service for principal variation lines up to target depth.
 * PLAIN ENGLISH: Asks the Stockfish chess engine to analyze the current position up to a specific search depth.
 */
export async function getEngineAnalysis(fen: string, depth: number): Promise<EngineLine[]> {
  const result = await safeFetch<EngineLine[]>(`/api/analysis/engine?fen=${encodeURIComponent(fen)}&depth=${depth}`);

  if ('error' in result && result.error) {
    return [];
  }
  return result as EngineLine[];
}

/**
 * TECHNICAL: Queries Maia neural network endpoint for human-like move selection for a given FEN.
 * PLAIN ENGLISH: Asks the Maia AI which move a human player would most likely choose.
 */
export async function getMaiaMove(fen: string): Promise<string> {
  const result = await safeFetch<{ move: string }>(`/api/analysis/maia?fen=${encodeURIComponent(fen)}`);

  if ('error' in result && result.error) {
    return '';
  }
  return (result as { move: string }).move || '';
}

/**
 * TECHNICAL: Queries Syzygy 7-piece endgame tablebase API for exact win/draw/loss evaluation.
 * PLAIN ENGLISH: Looks up exact endgame solution from the tablebase when 7 or fewer pieces remain.
 */
export async function getTablebaseResult(fen: string): Promise<TablebaseResult | null> {
  const result = await safeFetch<TablebaseResult>(`/api/analysis/tablebase?fen=${encodeURIComponent(fen)}`);

  if ('error' in result && result.error) {
    return null;
  }
  return result as TablebaseResult;
}

/**
 * TECHNICAL: Queries opening database for ECO code, opening title, and master game frequency.
 * PLAIN ENGLISH: Gets the official opening name and statistics for the current board setup.
 */
export async function getOpeningInfo(fen: string): Promise<OpeningInfo | null> {
  const result = await safeFetch<OpeningInfo>(`/api/analysis/opening?fen=${encodeURIComponent(fen)}`);

  if ('error' in result && result.error) {
    return null;
  }
  return result as OpeningInfo;
}
