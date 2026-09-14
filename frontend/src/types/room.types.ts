/**
 * TECHNICAL: Type definitions for room-based multiplayer chess sessions, spectator events,
 * and host/participant settings interfaces.
 *
 * PLAIN ENGLISH: Contains data structures for creating, joining, and viewing game rooms.
 */

export type RoomStatus = 'waiting' | 'active' | 'finished';

export interface RoomSettings {
  timeControl: string;
  variant: string;
  isPrivate: boolean;
}

export interface Spectator {
  userId: string;
  username: string;
  joinedAt: string;
}

export interface Room {
  roomId: string;
  code: string;
  hostId: string;
  guestId: string | null;
  status: RoomStatus;
  settings: RoomSettings;
  spectators: Spectator[];
  createdAt: string;
  currentFen?: string;
}

export interface CreateRoomRequest {
  timeControl: string;
  variant: string;
  colorPreference?: 'white' | 'black' | 'random';
  isPrivate?: boolean;
}

export interface JoinRoomRequest {
  code: string;
  asSpectator?: boolean;
}
