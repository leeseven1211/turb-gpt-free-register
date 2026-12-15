import { ApiError } from '../client';
import { parseTeamJson } from './json';

export class TeamApiError extends ApiError {
  field: string | null;
  retryable: boolean;
  details: Readonly<Record<string, unknown>>;
  requestId: string;

  constructor(
    message: string,
    status: number,
    options: {
      code?: string;
      field?: string | null;
      retryable?: boolean;
      details?: Record<string, unknown> | null;
      requestId?: string;
    } = {},
  ) {
    super(message, status, options.code || '');
    this.name = 'TeamApiError';
    this.field = options.field ?? null;
    this.retryable = Boolean(options.retryable);
    this.details = Object.freeze({ ...(options.details || {}) });
    this.requestId = options.requestId || '';
  }
}

interface TeamSuccessEnvelope<T> {
  ok: true;
  request_id?: string;
  data: T;
}

interface TeamErrorEnvelope {
  ok?: false;
  request_id?: string;
  error?:
    | string
    | {
        code?: string;
        message?: string;
        field?: string | null;
        retryable?: boolean;
        details?: Record<string, unknown>;
      };
  message?: string;
  code?: string;
}

function redirectLogin(): never {
  const next = `${window.location.pathname}${window.location.search}${window.location.hash}`;
  window.location.assign(`/login?next=${encodeURIComponent(next)}`);
  throw new TeamApiError('登录已失效，正在跳转登录页', 401, { code: 'unauthorized' });
}

export function buildQuery(params: object): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue;
    search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : '';
}

function generateIdempotencyKey(): string {
  const uuid = globalThis.crypto?.randomUUID?.();
  if (uuid && uuid.length >= 16) return uuid;
  return `team-${Date.now()}-${Math.random().toString(36).slice(2, 12)}-${Math.random().toString(36).slice(2, 10)}`;
}

const TERMINAL_STATUSES = new Set([400, 403, 404, 409, 410, 422, 429]);

export async function teamEnvelopeRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  headers.set('Accept', 'application/json');
  const response = await fetch(path, {
    credentials: 'same-origin',
    ...options,
    headers,
  });

  if (
    response.status === 401 ||
    (response.redirected && new URL(response.url, window.location.origin).pathname === '/login')
  ) {
    redirectLogin();
  }

  const rawText = await response.text();
  let parsed: unknown = null;
  if (rawText) {
    try {
      parsed = parseTeamJson(rawText);
    } catch {
      throw new TeamApiError(
        response.ok ? '服务器返回了无法识别的 Team 数据' : `请求失败（HTTP ${response.status}）`,
        response.status,
      );
    }
  }

  const record =
    parsed && typeof parsed === 'object'
      ? (parsed as TeamErrorEnvelope & Partial<TeamSuccessEnvelope<T>>)
      : null;

  if (!response.ok || !record || record.ok !== true || !('data' in record)) {
    const errObj = record && typeof record.error === 'object' && record.error ? record.error : null;
    const message =
      errObj?.message ||
      (typeof record?.error === 'string' ? record.error : '') ||
      record?.message ||
      `请求失败（HTTP ${response.status}）`;
    const code = errObj?.code || record?.code || '';
    throw new TeamApiError(message, response.status, {
      code,
      field: errObj?.field ?? null,
      retryable: errObj?.retryable ?? response.status >= 500,
      details: errObj?.details ?? null,
      requestId: String(record?.request_id || ''),
    });
  }

  return record.data as T;
}

/**
 * 带会话级幂等恢复的写请求：
 * - 网络异常或 5xx 重试同一意图时复用同一 `Idempotency-Key`
 * - 成功后或收到明确业务终态错误（400/403/404/409/410/422/429）时清理旧键，允许用户调整后重新发起
 */
export async function teamMutate<T>(
  intentScope: string,
  method: 'POST' | 'PATCH' | 'DELETE',
  path: string,
  body?: object,
  signal?: AbortSignal,
): Promise<T> {
  const signature = JSON.stringify({ method, path, body: body ?? null });
  const storageKey = `turb_team_intent:${intentScope}:${signature}`;
  const bodyKey =
    body && 'idempotency_key' in body && typeof body.idempotency_key === 'string'
      ? body.idempotency_key.trim()
      : '';
  let idempotencyKey = bodyKey;
  try {
    idempotencyKey ||= sessionStorage.getItem(storageKey) || '';
  } catch {
    /* 存储受限时退化为单次内存键 */
  }
  if (!idempotencyKey || idempotencyKey.length < 16) {
    idempotencyKey = generateIdempotencyKey();
    try {
      sessionStorage.setItem(storageKey, idempotencyKey);
    } catch {
      /* 忽略 sessionStorage 写入限制 */
    }
  }
  const clearKey = () => {
    try {
      sessionStorage.removeItem(storageKey);
    } catch {
      /* 忽略 sessionStorage 清理限制 */
    }
  };

  try {
    const headers: Record<string, string> = {
      'Idempotency-Key': idempotencyKey,
    };
    if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
    }
    const data = await teamEnvelopeRequest<T>(path, {
      method,
      headers,
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
      signal,
    });
    clearKey();
    return data;
  } catch (error) {
    if (error instanceof TeamApiError && TERMINAL_STATUSES.has(error.status)) {
      clearKey();
    }
    throw error;
  }
}
