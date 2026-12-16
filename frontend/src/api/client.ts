/** 统一处理 HTTP 状态和现有两种错误响应，不改变服务端业务契约。 */
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public code = '',
    public readonly unavailableFeature = '',
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

const unauthorizedListeners = new Set<() => void>();

export function onUnauthorized(listener: () => void): () => void {
  unauthorizedListeners.add(listener);
  return () => {
    unauthorizedListeners.delete(listener);
  };
}

function notifyUnauthorized(path: string, status: number): void {
  if (status !== 401 || path.startsWith('/api/auth/')) return;
  for (const listener of [...unauthorizedListeners]) {
    listener();
  }
}

const object = (value: unknown): Record<string, unknown> | null =>
  value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null;

export async function request<T>(
  path: string,
  options: RequestInit = {},
  decode?: (text: string) => unknown,
): Promise<T> {
  const response = await fetch(path, { credentials: 'same-origin', ...options });
  notifyUnauthorized(path, response.status);
  const contentType = response.headers.get('content-type') || '';
  if (!contentType.includes('application/json')) {
    throw new ApiError(
      response.redirected || response.status === 401
        ? '登录已失效，请重新登录后刷新。'
        : `服务返回了非 JSON 响应（HTTP ${response.status}）`,
      response.status,
    );
  }
  const rawPayload: unknown = decode ? decode(await response.text()) : await response.json();
  const body = object(rawPayload);
  if (!response.ok || body?.ok === false) {
    const error = body?.error;
    const errorObj = object(error);
    const unavailableFeature =
      response.status === 503 && body?.ok === false && typeof body.feature === 'string' ? body.feature : '';
    const message =
      typeof error === 'string'
        ? error
        : typeof errorObj?.message === 'string' && errorObj.message
          ? errorObj.message
          : typeof body?.message === 'string' && body.message
            ? body.message
            : `请求失败（HTTP ${response.status}）`;
    const code =
      typeof errorObj?.code === 'string' && errorObj.code
        ? errorObj.code
        : typeof body?.error_code === 'string' && body.error_code
          ? body.error_code
          : typeof body?.code === 'string'
            ? body.code
            : '';
    throw new ApiError(message, response.status, code, unavailableFeature);
  }
  return rawPayload as T;
}

export function isAbort(error: unknown): boolean {
  return error instanceof Error && error.name === 'AbortError';
}
