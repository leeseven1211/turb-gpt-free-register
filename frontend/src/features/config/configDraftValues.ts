import type {
  ConfigCompositeDraft,
  ConfigFieldErrors,
  ConfigUpdates,
  ConfigValue,
  SecretDraft,
} from './contracts';

export interface DraftEntry {
  value: ConfigValue;
  generation: number;
  secret?: SecretDraft;
  composite?: ConfigCompositeDraft;
  forced?: boolean;
}

export const cloneDraftValue = <T>(value: T): T =>
  value === undefined ? value : JSON.parse(JSON.stringify(value));

export const draftValuesEqual = (left: unknown, right: unknown): boolean =>
  JSON.stringify(left) === JSON.stringify(right);

export function resolveCompositeFieldValue(key: string, draft: ConfigCompositeDraft): ConfigValue {
  if (key === 'PROXY_POOL_WAIT_TIMEOUT') {
    return draft.mode === 'timed' ? (draft.raw.trim() === '' ? null : Number(draft.raw)) : 0;
  }
  if (key === 'SMS_MAX_PRICE') {
    return draft.mode === 'limited' ? draft.raw : '';
  }
  return draft.raw;
}

export function validateCompositeDrafts(
  updates: ConfigUpdates,
  entries: Record<string, DraftEntry>,
): ConfigFieldErrors {
  const found: ConfigFieldErrors = {};
  for (const key of Object.keys(updates)) {
    const composite = entries[key]?.composite;
    if (!composite) continue;
    if (
      key === 'PROXY_POOL_WAIT_TIMEOUT' &&
      composite.mode === 'timed' &&
      (!composite.raw.trim() || !Number.isFinite(Number(composite.raw)) || Number(composite.raw) <= 0)
    ) {
      found[key] = '请填写限时等待秒数，或切换为持续等待';
    }
    if (
      key === 'SMS_MAX_PRICE' &&
      composite.mode === 'limited' &&
      (!composite.raw.trim() || !Number.isFinite(Number(composite.raw)) || Number(composite.raw) < 0)
    ) {
      found[key] = '请填写短信价格上限，或切换为不设上限';
    }
  }
  return found;
}
