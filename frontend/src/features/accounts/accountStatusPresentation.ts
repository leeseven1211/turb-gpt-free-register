import {
  accountIsDeactivated,
  asAccountRecord,
  formatAccountDateTime,
  formatPlanTime,
} from './accountFilterLabels';

export interface AccountCompactDisplay {
  label: string;
  style: 'ok' | 'fail' | 'run' | 'skip' | 'mute';
  title?: string;
  secondary?: string;
  secondaryTitle?: string;
}

export interface AccountPasswordAuthDisplay {
  label: string;
  cellLabel: string;
  tone: 'warning' | 'success' | 'danger' | 'neutral';
}

export interface TokenDisplayState {
  key: 'missing' | 'invalid' | 'expired' | 'normal' | 'unverified';
  label: string;
  title: string;
}

export function compactAccountStatus(text: string, fallback: string): string {
  return Array.from(text).length > 10 ? fallback : text;
}

export function liveCheckHttpStatus(row: object): number | null {
  const r = asAccountRecord(row);
  const direct = Number.parseInt(String(r.live_check_http_status ?? ''), 10);
  if (Number.isFinite(direct) && direct >= 100 && direct <= 599) return direct;
  const matched = String(r.live_check_error ?? '').match(/\bHTTP\s*([1-5]\d{2})\b/i);
  return matched ? Number.parseInt(matched[1]!, 10) : null;
}

export function tokenVerificationHttpStatus(row: object): number | null {
  const r = asAccountRecord(row);
  if (r.token_state === 'invalid_401') return 401;
  if (r.token_state === 'invalid_403') return 403;
  const code = Number.parseInt(String(r.token_verification_http_status ?? ''), 10);
  return Number.isFinite(code) && code >= 100 && code <= 599 ? code : null;
}

export function tokenDisplayState(row: object): TokenDisplayState {
  const r = asAccountRecord(row);
  if (r.token_state === 'none' || (!r.token_state && !r.has_access_token)) {
    return { key: 'missing', label: '无 Token', title: '账号没有 Token' };
  }
  const expiryText = formatAccountDateTime(r.token_expires_at) || '未知';
  const tokenState = String(r.token_state ?? '');
  if (['invalid_401', 'invalid_403', 'invalid_other'].includes(tokenState)) {
    const code = tokenVerificationHttpStatus(r);
    const reason = String(r.token_verification_cause_code || '当前 Token 未通过认证验证');
    return {
      key: 'invalid',
      label: `失效 · ${code || '未知'}`,
      title: `${code ? `HTTP ${code}` : '状态码未知'}；${reason}；JWT 标称到期：${expiryText}；点击复制完整 Token`,
    };
  }
  if (tokenState === 'expired') {
    return { key: 'expired', label: '过期', title: `Token 到期：${expiryText}；点击复制完整 Token` };
  }
  if (tokenState === 'has') {
    return {
      key: 'normal',
      label: '正常',
      title: `当前 Token 已验证；Token 到期：${expiryText}；点击复制完整 Token`,
    };
  }
  return {
    key: 'unverified',
    label: '待验证',
    title: '当前 Token 已保存，尚无对应的有效核验结果；点击复制完整 Token',
  };
}

export function accountCodexDisplay(row: object): AccountCompactDisplay {
  const r = asAccountRecord(row);
  const status = String(r.codex_status ?? '').toLowerCase();
  // 旧记录可能把执行态直接存在 codex_status。
  const execution = String(r.codex_execution_status || status).toLowerCase();
  const active = ['queued', 'running', 'cancelling'].includes(execution);
  const reason = String(r.codex_error || (active ? '授权处理中' : ''));
  const display = (
    label: string,
    style: AccountCompactDisplay['style'],
    title = reason,
  ): AccountCompactDisplay => ({
    label,
    style,
    title,
    secondary: compactAccountStatus(reason, '执行异常'),
    secondaryTitle: reason,
  });
  if (accountIsDeactivated(r)) return display('封号', 'fail', '账号已确认停用/封禁');
  if (active) {
    const map: Record<string, string> = { queued: '排队中', running: '补跑中', cancelling: '停止中' };
    return display(map[execution] || '补跑中', 'run');
  }
  if (status === 'success' || status === 'completed') return display('已通过', 'ok');
  if (status === 'retrying') return display('补跑中', 'run');
  if (status === 'stopped') return display('已停止', 'mute');
  if (status === 'failed') return display('失败', 'fail');
  if (status === 'pending_confirmation' || r.codex_credential_state === 'pending_confirmation') {
    return display('凭据核验缺失', 'mute');
  }
  if (status === 'skipped') return display('已跳过', 'skip');
  return display('-', 'mute');
}

export function accountHealthDisplay(row: object): AccountCompactDisplay {
  const r = asAccountRecord(row);
  if (accountIsDeactivated(r)) {
    const reason = String(r.account_status_reason ?? '').trim();
    return {
      label: '已废号',
      style: 'fail',
      title: reason,
      secondary: compactAccountStatus(reason, '账号已停用'),
      secondaryTitle: reason,
    };
  }
  const token = tokenDisplayState(r);
  if (token.key === 'invalid') {
    const code = tokenVerificationHttpStatus(r);
    const reason = String(r.token_verification_cause_code ?? '').trim();
    return {
      label: 'Token 异常',
      style: 'fail',
      title: token.title,
      secondary: code ? `HTTP ${code}` : compactAccountStatus(reason, '认证未通过'),
      secondaryTitle: reason || token.title,
    };
  }
  if (token.key === 'expired') return { label: 'Token 过期', style: 'fail', title: token.title };
  if (['queued', 'running'].includes(String(r.live_check_status ?? '').toLowerCase())) {
    return { label: '查活中', style: 'mute' };
  }
  if (token.key === 'normal') {
    const checkedAt = formatPlanTime(r.token_verification_checked_at);
    return {
      label: 'Token 有效',
      style: 'ok',
      title: `当前 Token 验证通过：${checkedAt || '时间未记录'}`,
      secondary: checkedAt ? checkedAt.replace(/^\d{4}-/, '') : '时间未记录',
      secondaryTitle: checkedAt,
    };
  }
  return { label: token.key === 'missing' ? '无 Token' : '待验证', style: 'mute', title: token.title };
}

export function accountPasswordAuthDisplay(row: object): AccountPasswordAuthDisplay {
  const r = asAccountRecord(row);
  const states: Record<string, AccountPasswordAuthDisplay> = {
    change_required: { label: '需要修改密码', cellLabel: '需改密', tone: 'warning' },
    verified: { label: '登录验证通过', cellLabel: '已验证', tone: 'success' },
    accepted: { label: '密码设置被接受', cellLabel: '设置已接受', tone: 'success' },
    rejected: { label: '密码被拒绝', cellLabel: '被拒绝', tone: 'danger' },
    unknown: { label: '密码验证记录不完整', cellLabel: '记录不完整', tone: 'warning' },
    skipped: { label: '未提交', cellLabel: '未提交', tone: 'neutral' },
  };
  const status = String(r.last_password_auth_status ?? '');
  return Object.hasOwn(states, status)
    ? states[status]!
    : { label: '未验证', cellLabel: '未验证', tone: 'neutral' };
}
