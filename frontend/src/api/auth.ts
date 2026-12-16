import { request } from './client';

export interface AuthSessionResponse {
  ok: boolean;
  authenticated: boolean;
}

export interface AuthLoginResponse {
  ok: boolean;
  authenticated?: boolean;
  error?: string;
}

export function fetchAuthSession(): Promise<AuthSessionResponse> {
  return request<AuthSessionResponse>('/api/auth/session', {
    method: 'GET',
    cache: 'no-store',
  });
}

export function loginWithAuthCode(authCode: string, remember: boolean): Promise<AuthLoginResponse> {
  return request<AuthLoginResponse>('/api/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ auth_code: authCode, remember }),
  });
}

export async function logoutSession(): Promise<void> {
  await request<{ ok: boolean }>('/logout', {
    method: 'POST',
    headers: { Accept: 'application/json' },
  });
}
