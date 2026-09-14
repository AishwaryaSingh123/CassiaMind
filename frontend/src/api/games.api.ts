/**
 * TECHNICAL: API client module for importing chess games from Chess.com and Lichess APIs,
 * uploading local PGN text, and fetching user game history records.
 *
 * PLAIN ENGLISH: Connects the app to Chess.com and Lichess to import your past games or upload PGN files.
 */

import { safeFetch } from './client';
import type { Game } from '../types/chess.types';

/**
 * TECHNICAL: Requests server-side import of user's public games from Chess.com API.
 * PLAIN ENGLISH: Imports games played on your Chess.com account.
 */
export async function importFromChessCom(username: string): Promise<Game[]> {
  const result = await safeFetch<Game[]>(`/api/games/import/chesscom?username=${encodeURIComponent(username)}`, {
    method: 'POST'
  });

  if ('error' in result && result.error) {
    return [];
  }
  return result as Game[];
}

/**
 * TECHNICAL: Requests server-side import of user's public games from Lichess API.
 * PLAIN ENGLISH: Imports games played on your Lichess account.
 */
export async function importFromLichess(username: string): Promise<Game[]> {
  const result = await safeFetch<Game[]>(`/api/games/import/lichess?username=${encodeURIComponent(username)}`, {
    method: 'POST'
  });

  if ('error' in result && result.error) {
    return [];
  }
  return result as Game[];
}

/**
 * TECHNICAL: Posts raw PGN file string to /api/games/upload-pgn for SAN parsing and database insertion.
 * PLAIN ENGLISH: Uploads a PGN file from your computer to analyze.
 */
export async function uploadPGN(pgnText: string): Promise<Game[]> {
  const result = await safeFetch<Game[]>('/api/games/upload-pgn', {
    method: 'POST',
    body: JSON.stringify({ pgn: pgnText })
  });

  if ('error' in result && result.error) {
    return [];
  }
  return result as Game[];
}

/**
 * TECHNICAL: Fetches historical game records associated with a specific userId from PostgreSQL.
 * PLAIN ENGLISH: Retrieves your saved game history list.
 */
export async function getGameHistory(userId: string): Promise<Game[]> {
  const result = await safeFetch<Game[]>(`/api/games/user/${encodeURIComponent(userId)}`);

  if ('error' in result && result.error) {
    return [];
  }
  return result as Game[];
}

/**
 * TECHNICAL: Retrieves full single game detail record by gameId.
 * PLAIN ENGLISH: Fetches one specific game by its ID.
 */
export async function getGameById(gameId: string): Promise<Game | null> {
  const result = await safeFetch<Game>(`/api/games/${encodeURIComponent(gameId)}`);

  if ('error' in result && result.error) {
    return null;
  }
  return result as Game;
}
