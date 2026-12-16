import { accountIsDeactivated, asAccountRecord } from './accountFilterLabels';
import {
  tokenDisplayState,
  tokenVerificationHttpStatus,
  type AccountCompactDisplay,
  type TokenDisplayState,
} from './accountStatusPresentation';

export interface TokenCellModel {
  kind: 'token';
  missing: boolean;
  key: TokenDisplayState['key'];
  label: string;
  title: string;
  httpStatus: number | null;
  accountId: string;
  copyId?: string;
}

export interface StatusLinesCellModel {
  kind: 'status_lines';
  className: 'acc-v2-account-status' | 'acc-v2-codex';
  display: AccountCompactDisplay;
}

export interface TotpCellModel {
  kind: 'totp';
  accountId: string;
  totpEnabled: boolean;
  manualImport: boolean;
  deactivated: boolean;
}

export interface TimesCellLine {
  label: string;
  datetime: string;
  display: string;
}

export interface TimesCellModel {
  kind: 'time';
  tooltip: string;
  lines: TimesCellLine[];
}

export interface EmailInvalidBadgeModel {
  label: string;
  title: string;
}

export function buildTokenCellModel(row: object): TokenCellModel {
  const r = asAccountRecord(row);
  const state = tokenDisplayState(r);
  return {
    kind: 'token',
    missing: state.key === 'missing',
    key: state.key,
    label: state.key === 'invalid' ? '失效' : state.label,
    title: state.title,
    httpStatus: state.key === 'invalid' ? tokenVerificationHttpStatus(r) : null,
    accountId: String(r.id ?? ''),
  };
}

export function buildTotpCellModel(row: object): TotpCellModel {
  const r = asAccountRecord(row);
  return {
    kind: 'totp',
    accountId: String(r.id ?? ''),
    totpEnabled: Boolean(r.totp_enabled),
    manualImport:
      String(r.email_source ?? '')
        .trim()
        .toLowerCase() === 'manual_import',
    deactivated: accountIsDeactivated(r),
  };
}

export function buildTimesCellModel(row: object): TimesCellModel {
  const r = asAccountRecord(row);
  const full = (value: unknown) => String(value || '-').replace('T', ' ');
  const shortTime = (value: unknown) => {
    const text = full(value);
    const match = text.match(/^\d{4}-(\d{2}-\d{2})(?:\s+(\d{2}:\d{2}))?/);
    return match ? [match[1], match[2]].filter(Boolean).join(' ') : text;
  };
  const makeLine = (label: string, value: unknown): TimesCellLine => ({
    label,
    datetime: String(value || ''),
    display: shortTime(value),
  });
  if (
    String(r.email_source ?? '')
      .trim()
      .toLowerCase() === 'manual_import'
  ) {
    const importedAt = r.manual_imported_at || r.created_at;
    return {
      kind: 'time',
      tooltip: `导入 ${full(importedAt)}；更新 ${full(r.updated_at)}`,
      lines: [makeLine('导入', importedAt), makeLine('更新', r.updated_at)],
    };
  }
  return {
    kind: 'time',
    tooltip: `创建 ${full(r.created_at)}；更新 ${full(r.updated_at)}`,
    lines: [makeLine('创建', r.created_at), makeLine('更新', r.updated_at)],
  };
}

export function buildEmailInvalidBadgeModel(row: object): EmailInvalidBadgeModel | null {
  const r = asAccountRecord(row);
  if (r.email_invalid !== true) return null;
  const detail = [
    String(r.email_invalid_reason || '该账号关联邮箱已标记失效'),
    r.email_invalid_at ? `标记时间：${String(r.email_invalid_at)}` : '',
  ]
    .filter(Boolean)
    .join('；');
  return { label: '邮箱失效', title: detail };
}
