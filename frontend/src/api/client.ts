/**
 * TECHNICAL: Base HTTP client wrapper utilizing fetch API with JWT header injection,
 * safe error trapping, and base URL resolution.
 *
 * PLAIN ENGLISH: Handles sending network requests to the backend server with your login key attached.
 */

export interface ApiError {
  error: true;
  message: string;
  statusCode?: number;
}

export function getBaseUrl(): string {
  const metaEnv = (import.meta as unknown as { env?: Record<string, string> }).env;
  return metaEnv?.VITE_API_BASE_URL || 'http://localhost:8000';
}

export function getAuthHeaders(): Record<string, string> {
  const token = localStorage.getItem('token') || localStorage.getItem('access_token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json'
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

export async function safeFetch<T>(endpoint: string, options: RequestInit = {}): Promise<T | ApiError> {
  try {
    const url = `${getBaseUrl()}${endpoint.startsWith('/') ? endpoint : '/' + endpoint}`;
    const headers = { ...getAuthHeaders(), ...(options.headers as Record<string, string>) };

    const response = await fetch(url, { ...options, headers });

    if (!response.ok) {
      const errorText = await response.text();
      let errorMsg = `HTTP Error ${response.status}: ${response.statusText}`;
      try {
        const jsonErr = JSON.parse(errorText);
        errorMsg = jsonErr.detail || jsonErr.message || errorMsg;
      } catch {
        // Use default text
      }

      console.error(`[API Error] ${options.method || 'GET'} ${url}`, errorMsg);
      return { error: true, message: errorMsg, statusCode: response.status };
    }

    const data = await response.json();
    return data as T;
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : 'Network request failed';
    console.error(`[Network Error] ${endpoint}`, message);
    return { error: true, message };
  }
}
