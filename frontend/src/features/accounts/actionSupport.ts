import { ownProperty, splitActionDescriptor } from './accountActionShared';

export interface BulkCopyConfig {
  field: string;
  empty: string;
  success(count: number): string;
  error: string;
  feedback?: false;
  copyFailed?: string;
}

export const bulkCopies: Readonly<Record<string, BulkCopyConfig>> = {
  copySelectedAccountTokens: {
    field: 'access_token',
    empty: '选中账号没有可复制 Token',
    success: (n) => `已复制 ${n} 个 Token`,
    error: '复制失败: ',
  },
  copySelectedAccountLines: {
    field: 'account_credentials_line',
    empty: '选中账号没有可复制整行',
    success: (n) => `已复制 ${n} 行`,
    error: '复制失败: ',
  },
  copySelectedAccountEmails: {
    field: 'email',
    empty: '选中账号没有可复制的邮箱',
    success: (n) => `已复制 ${n} 个邮箱`,
    error: '复制邮箱失败: ',
    feedback: false,
    copyFailed: '复制邮箱失败',
  },
  copySelectedAccountPasswords: {
    field: 'account_password_line',
    empty: '选中账号均未在本地保存密码',
    success: (n) => `已复制 ${n} 个账号密码；本地未保存密码的账号已跳过`,
    error: '复制密码失败: ',
  },
  copySelectedAccountTotpSecrets: {
    field: 'totp_secret',
    empty: '选中账号没有已设置的 2FA 密钥',
    success: (n) => `已复制 ${n} 个 2FA 密钥；未设置 2FA 的账号已跳过`,
    error: '复制 2FA 失败: ',
  },
};

export const secretLabels: Readonly<Record<string, string>> = {
  copy_line: '账号整行已复制',
  chatgpt_session: 'ChatGPT session 已复制',
  account_password: '账号密码已复制',
  totp_secret: 'TOTP 密钥已复制',
  access_token: 'Token 已复制',
  manual_import_line: '手动导入资料已复制',
};

export const downloadErrors: Readonly<Record<string, string>> = {
  downloadSelectedAccountTxt: '生成 TXT 失败: ',
  downloadSelectedAccountSessions: '下载 Session 失败: ',
  downloadSelectedCpa: '下载 CPA 失败: ',
};

export function isDirectAccountActionSupported(descriptor: string): boolean {
  const { name, value, hasValue } = splitActionDescriptor(descriptor);
  if (name === 'account-copy-secret') return hasValue && ownProperty(secretLabels, value);
  return (
    !hasValue &&
    (name === 'account-totp-copy' || ownProperty(bulkCopies, name) || ownProperty(downloadErrors, name))
  );
}

/** Preserve the legacy falsy-value filter; reject malformed truthy values instead of copying objects. */
export function secretValue(value: unknown): string {
  if (!value) return '';
  if (typeof value !== 'string') throw new Error('服务端响应格式无效');
  return value;
}

export function nonNegativeIntegerCount(value: unknown): number {
  const number = Number(value || 0);
  if (!Number.isFinite(number) || !Number.isInteger(number) || number < 0)
    throw new Error('服务端响应格式无效');
  return number;
}

export function downloadReference(result: Record<string, unknown>): { url: string; filename: string } {
  if (result.download_url == null || result.download_url === '') throw new Error('服务端未返回下载地址');
  if (
    typeof result.download_url !== 'string' ||
    (result.filename != null && typeof result.filename !== 'string')
  )
    throw new Error('服务端响应格式无效');
  if (!result.download_url.trim()) throw new Error('服务端未返回下载地址');
  return { url: result.download_url, filename: (result.filename as string) || '' };
}
