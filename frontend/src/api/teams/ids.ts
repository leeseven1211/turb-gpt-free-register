import type { TeamDecimalId } from './contracts';

const POSITIVE_DECIMAL_RE = /^[1-9]\d*$/;

const MAX_LOCAL_ID = '9223372036854775807';

/** 校验并原样返回正整数十进制字符串，禁止转成 JavaScript Number。 */
export function teamDecimalId(value: unknown, label = '标识'): TeamDecimalId {
  const normalized =
    typeof value === 'number' && Number.isSafeInteger(value) && value > 0
      ? String(value)
      : typeof value === 'string'
        ? value.trim()
        : '';
  if (
    !POSITIVE_DECIMAL_RE.test(normalized) ||
    normalized.length > MAX_LOCAL_ID.length ||
    (normalized.length === MAX_LOCAL_ID.length && normalized > MAX_LOCAL_ID)
  ) {
    throw new Error(`${label}格式无效`);
  }
  return normalized;
}

export function optionalTeamDecimalId(value: unknown): TeamDecimalId | null {
  if (value === null || value === undefined || value === '' || value === 0 || value === '0') {
    return null;
  }
  return teamDecimalId(value);
}
