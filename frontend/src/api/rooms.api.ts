/**
 * TECHNICAL: API client module for room management endpoints supporting room creation,
 * player/spectator joining, room settings updates, and room departure.
 *
 * PLAIN ENGLISH: Connects to the backend server to create game rooms, join existing rooms, and update settings.
 */

import { safeFetch } from './client';
import type { Room, CreateRoomRequest, JoinRoomRequest, RoomSettings } from '../types/room.types';

/**
 * TECHNICAL: Sends CreateRoomRequest payload to /api/rooms to instantiate a new game room session.
 * PLAIN ENGLISH: Creates a new room so you can play chess with a friend or opponent.
 */
export async function createRoom(req: CreateRoomRequest): Promise<Room> {
  const result = await safeFetch<Room>('/api/rooms', {
    method: 'POST',
    body: JSON.stringify(req)
  });

  if ('error' in result && result.error) {
    return {
      roomId: '',
      code: '',
      hostId: '',
      guestId: null,
      status: 'waiting',
      settings: { timeControl: '10+0', variant: 'standard', isPrivate: false },
      spectators: [],
      createdAt: ''
    };
  }
  return result as Room;
}

/**
 * TECHNICAL: Posts JoinRoomRequest to /api/rooms/join to add current user as player or spectator.
 * PLAIN ENGLISH: Joins an existing game room using a room code.
 */
export async function joinRoom(req: JoinRoomRequest): Promise<Room> {
  const result = await safeFetch<Room>('/api/rooms/join', {
    method: 'POST',
    body: JSON.stringify(req)
  });

  if ('error' in result && result.error) {
    return {
      roomId: '',
      code: req.code,
      hostId: '',
      guestId: null,
      status: 'waiting',
      settings: { timeControl: '10+0', variant: 'standard', isPrivate: false },
      spectators: [],
      createdAt: ''
    };
  }
  return result as Room;
}

/**
 * TECHNICAL: Fetches current Room session state by room code string.
 * PLAIN ENGLISH: Looks up a room's details using its code.
 */
export async function getRoomByCode(code: string): Promise<Room> {
  const result = await safeFetch<Room>(`/api/rooms/code/${encodeURIComponent(code)}`);

  if ('error' in result && result.error) {
    return {
      roomId: '',
      code,
      hostId: '',
      guestId: null,
      status: 'waiting',
      settings: { timeControl: '10+0', variant: 'standard', isPrivate: false },
      spectators: [],
      createdAt: ''
    };
  }
  return result as Room;
}

/**
 * TECHNICAL: Sends POST request to /api/rooms/:roomId/leave to remove current user from active participants.
 * PLAIN ENGLISH: Leaves the current room.
 */
export async function leaveRoom(roomId: string): Promise<void> {
  await safeFetch<void>(`/api/rooms/${encodeURIComponent(roomId)}/leave`, {
    method: 'POST'
  });
}

/**
 * TECHNICAL: Patches RoomSettings on /api/rooms/:roomId/settings for room host.
 * PLAIN ENGLISH: Updates room settings like time controls or privacy settings.
 */
export async function updateRoomSettings(roomId: string, settings: Partial<RoomSettings>): Promise<Room> {
  const result = await safeFetch<Room>(`/api/rooms/${encodeURIComponent(roomId)}/settings`, {
    method: 'PATCH',
    body: JSON.stringify(settings)
  });

  if ('error' in result && result.error) {
    return {
      roomId,
      code: '',
      hostId: '',
      guestId: null,
      status: 'waiting',
      settings: { timeControl: '10+0', variant: 'standard', isPrivate: false, ...settings },
      spectators: [],
      createdAt: ''
    };
  }
  return result as Room;
}
