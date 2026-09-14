/**
 * TECHNICAL: Auth endpoint API client wrapping user registration, login, token refresh, and logout calls.
 *
 * PLAIN ENGLISH: Provides functions for signing up, logging into your account, and logging out.
 */

import { safeFetch } from './client';

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  username: string;
}

export interface AuthResponse {
  token: string;
  userId: string;
  username: string;
}

/**
 * TECHNICAL: Sends user credentials to /api/auth/login and stores JWT in localStorage.
 * PLAIN ENGLISH: Logs the user in and saves the access token.
 */
export async function login(req: LoginRequest): Promise<AuthResponse> {
  const result = await safeFetch<AuthResponse>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify(req)
  });

  if ('error' in result && result.error) {
    return { token: '', userId: '', username: '' };
  }

  const authData = result as AuthResponse;
  if (authData.token) {
    localStorage.setItem('token', authData.token);
  }
  return authData;
}

/**
 * TECHNICAL: Posts new user payload to /api/auth/register and receives token response.
 * PLAIN ENGLISH: Creates a new user account.
 */
export async function register(req: RegisterRequest): Promise<AuthResponse> {
  const result = await safeFetch<AuthResponse>('/api/auth/register', {
    method: 'POST',
    body: JSON.stringify(req)
  });

  if ('error' in result && result.error) {
    return { token: '', userId: '', username: '' };
  }

  const authData = result as AuthResponse;
  if (authData.token) {
    localStorage.setItem('token', authData.token);
  }
  return authData;
}

/**
 * TECHNICAL: Clears JWT token from local storage and optionally notifies server auth logout endpoint.
 * PLAIN ENGLISH: Logs the user out and deletes saved login tokens.
 */
export async function logout(): Promise<void> {
  await safeFetch<void>('/api/auth/logout', { method: 'POST' });
  localStorage.removeItem('token');
  localStorage.removeItem('access_token');
}

/**
 * TECHNICAL: Calls /api/auth/refresh to exchange a refresh token for a new access token pair.
 * PLAIN ENGLISH: Refreshes your session token so you don't get logged out automatically.
 */
export async function refreshToken(): Promise<AuthResponse> {
  const result = await safeFetch<AuthResponse>('/api/auth/refresh', {
    method: 'POST'
  });

  if ('error' in result && result.error) {
    return { token: '', userId: '', username: '' };
  }

  const authData = result as AuthResponse;
  if (authData.token) {
    localStorage.setItem('token', authData.token);
  }
  return authData;
}
