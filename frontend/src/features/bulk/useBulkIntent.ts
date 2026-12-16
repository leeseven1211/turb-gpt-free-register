import type { BulkApi, BulkIntentClient, BulkIntentRecord, BulkRecord, BulkStorage } from './contracts';
import { BulkApiError } from '../../api/bulk';

const prefix = 'turb_bulk_intent:';
const rejected = new Set([400, 403, 404, 409, 410, 422, 429]);

function isRecord(value: unknown): value is BulkRecord {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

/** 仅用于匹配重跑意图，发给服务端的仍是首次提交时保存的正文。 */
function retryIdentity(body: BulkRecord): string {
  const normalized = { ...body };
  if (isRecord(body.source)) {
    const {
      observed_summary_revision: _observedSummaryRevision,
      observed_target_count: _observedTargetCount,
      ...source
    } = body.source;
    normalized.source = source;
  }
  if (isRecord(body.selection)) {
    const selection = { ...body.selection };
    const setFields = selection.kind === 'targets' ? ['target_ids'] : ['states', 'reason_codes'];
    for (const field of setFields) {
      const values = selection[field];
      if (Array.isArray(values)) selection[field] = [...new Set(values)].sort();
    }
    normalized.selection = selection;
  }
  return JSON.stringify(normalized, (_key, value) =>
    isRecord(value)
      ? Object.fromEntries(
          Object.keys(value)
            .sort()
            .map((key) => [key, value[key]]),
        )
      : value,
  );
}

/** 发送前持久化原始请求，结果不明时以原幂等键和正文找回回执。 */
export function createBulkIntent(
  api: BulkApi,
  storage: BulkStorage,
  randomKey: () => string,
): BulkIntentClient {
  const inflight = new Map<string, { signature: string; promise: Promise<unknown> }>();
  function decode(storageKey: string, value: string | null): BulkIntentRecord | null {
    if (!value) return null;
    const saved = JSON.parse(value) as { key?: unknown; signature?: unknown };
    if (typeof saved.key !== 'string' || typeof saved.signature !== 'string')
      throw new Error('未决请求记录无效，请先检查原回执');
    const original = JSON.parse(saved.signature) as { path?: unknown; body?: unknown };
    if (typeof original.path !== 'string' || !isRecord(original.body))
      throw new Error('未决请求内容无效，请先检查原回执');
    return {
      storageKey,
      key: saved.key,
      signature: saved.signature,
      path: original.path,
      body: original.body,
    };
  }
  function* records(scopeKey?: string) {
    for (let i = 0; i < storage.length; i++) {
      const key = storage.key(i);
      if (!key?.startsWith(prefix)) continue;
      // 旧版回执直接保存在批次键下，新版在其后追加独立的幂等键。
      if (scopeKey && key !== scopeKey && !key.startsWith(scopeKey + ':')) continue;
      const value = storage.getItem(key);
      let record: BulkIntentRecord | null;
      try {
        record = decode(key, value);
      } catch {
        // 单条损坏的回执保留原件，其余回执仍可独立找回。
        continue;
      }
      if (record) yield record;
    }
  }
  async function send<T>(
    storageKey: string,
    path: string,
    body: BulkRecord,
    originalKey?: string,
  ): Promise<T> {
    const signature = JSON.stringify({ path, body });
    const existing = inflight.get(storageKey);
    if (existing) {
      if (existing.signature !== signature)
        throw new BulkApiError(
          '上一请求未收到回执，请先找回原请求，再提交新内容。',
          0,
          'request_receipt_pending',
        );
      return existing.promise as Promise<T>;
    }
    const saved = decode(storageKey, storage.getItem(storageKey));
    if (saved && saved.signature !== signature)
      throw new BulkApiError(
        '上一请求未收到回执，请先找回原请求，再提交新内容。',
        0,
        'request_receipt_pending',
      );
    const key = saved?.key || originalKey || randomKey();
    storage.setItem(storageKey, JSON.stringify({ key, signature }));
    const promise = api
      .request<T>(path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
        body: JSON.stringify(body),
      })
      .then(
        (result) => {
          try {
            storage.removeItem(storageKey);
          } catch {
            /* 服务端已受理，留下的幂等键可安全重发。 */
          }
          return result;
        },
        (error) => {
          if (rejected.has(Number(error?.status)))
            try {
              storage.removeItem(storageKey);
            } catch {
              /* 保留服务端原始错误。 */
            }
          throw error;
        },
      )
      .finally(() => inflight.delete(storageKey));
    inflight.set(storageKey, { signature, promise });
    return promise;
  }
  function recover<T = BulkRecord>(record: BulkIntentRecord) {
    return send<T>(record.storageKey, record.path, record.body, record.key);
  }
  async function submit<T = BulkRecord>(scope: string, path: string, body: BulkRecord): Promise<T> {
    const scopeKey = prefix + scope;
    if (!/^retry:\d+$/.test(scope)) return send<T>(scopeKey, path, body);
    const identity = retryIdentity(body);
    for (const record of records(scopeKey)) {
      if (record.path === path && retryIdentity(record.body) === identity) return recover<T>(record);
    }
    const key = randomKey();
    return send<T>(`${scopeKey}:${key}`, path, body, key);
  }
  return { submit, recover, pending: () => [...records()] };
}
