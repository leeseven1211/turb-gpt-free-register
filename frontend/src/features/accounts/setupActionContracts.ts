import type { TaskId } from '../../api/taskIds';
import { ownProperty, splitActionDescriptor } from './accountActionShared';
import type { AccountTaskOpen } from './taskNavigation';
import type { AccountActionContext } from './useAccounts';

export type { AccountTaskOpen } from './taskNavigation';

export interface RegistrationRetryEntry {
  account_id?: number;
  email?: string;
  task_id?: TaskId;
  operation_task_id?: TaskId;
  run_id?: TaskId;
  operation_run_id?: TaskId;
  job_id?: TaskId;
  reason?: string;
  error?: string;
  [key: string]: unknown;
}

export interface RegistrationRetryReceipt {
  started: readonly RegistrationRetryEntry[];
  reused: readonly RegistrationRetryEntry[];
  skipped: readonly RegistrationRetryEntry[];
  started_count: number;
  reused_count: number;
  skipped_count: number;
}

export interface AccountSetupDependencies {
  refresh(context: AccountActionContext): Promise<unknown>;
  pollStatuses(context: AccountActionContext): Promise<unknown>;
  operationWorkers(): number;
  openTasks(options: AccountTaskOpen): void | Promise<unknown>;
  openTask?(id: TaskId, runId: TaskId | null): void | Promise<unknown>;
  openLog(jobId: TaskId): void | Promise<unknown>;
  /** Render entries as text/escaped values; the action owner supplies authoritative navigation. */
  showRegistrationResult(
    result: RegistrationRetryReceipt,
    context: AccountActionContext,
    open: (entries: readonly RegistrationRetryEntry[]) => Promise<void>,
  ): void;
}

export type SetupAccountAction =
  'password' | 'twofa' | 'password_change' | 'password_reset' | 'twofa_change' | 'complete';

export const setupAccountActions: Readonly<Record<SetupAccountAction, { label: string; type: string }>> = {
  password: { label: '补密码', type: 'password_setup' },
  twofa: { label: '补 2FA', type: 'twofa_setup' },
  password_change: { label: '修改密码', type: 'password_change' },
  password_reset: { label: '重置密码', type: 'password_reset_required' },
  twofa_change: { label: '修改 2FA', type: 'twofa_change' },
  complete: { label: '补全账号', type: 'account_completion' },
};

export const bulkSetupActions: Readonly<Record<string, SetupAccountAction>> = {
  addPasswordSelectedAccounts: 'password',
  addTwofaSelectedAccounts: 'twofa',
  changePasswordSelectedAccounts: 'password_change',
  resetPasswordSelectedAccounts: 'password_reset',
  changeTwofaSelectedAccounts: 'twofa_change',
  completeSelectedAccounts: 'complete',
};

const supported = new Set([
  'codex-stop',
  'codex-retry',
  'stopSelectedCodex',
  'retrySelectedCodex',
  'uploadSelectedCodexSub2',
  'account-registration-retry',
  'retryAccountRegistration',
]);

export function isSupportedSetupAction(descriptor: string): boolean {
  const { name, value, hasValue } = splitActionDescriptor(descriptor);
  if (name === 'account-action') return ownProperty(setupAccountActions, value);
  if (name === 'account-registration-task') return /^[1-9]\d*$/.test(value);
  return !hasValue && (supported.has(name) || ownProperty(bulkSetupActions, name));
}

export const isRetrySetupAction = (name: string) =>
  name === 'account-registration-retry' || name === 'retryAccountRegistration';

export const isSingleSetupAction = (name: string) => name.startsWith('account-') || name.startsWith('codex-');

export function setupErrorPrefix(name: string, details?: { label: string }): string {
  if (details) return `${details.label}失败: `;
  if (name === 'codex-stop') return '停止失败: ';
  if (name === 'codex-retry') return '触发补跑失败: ';
  if (name === 'stopSelectedCodex') return '停止选中补跑失败: ';
  if (name === 'retrySelectedCodex') return '批量补跑失败: ';
  if (name === 'uploadSelectedCodexSub2') return '批量上传 sub2 失败: ';
  return '注册重跑提交失败: ';
}

export function setupConfirmationMessage(params: {
  name: string;
  details?: { label: string };
  ids: readonly number[];
  id: number | undefined;
  email: string;
  labelEmail: string;
  retryLabel?: string | null;
  operationWorkers: number;
}): string {
  const { name, details, ids, id, email, labelEmail, retryLabel, operationWorkers } = params;
  if (details)
    return isSingleSetupAction(name)
      ? `${details.label}？\n\n${labelEmail}`
      : `确定${details.label}选中的 ${ids.length} 个账号吗？`;
  if (name === 'codex-stop')
    return `确定停止该账号的 Codex 补跑吗？\n\n${email}\n\n会发送停止信号并将状态标记为“已停止”。`;
  if (name === 'codex-retry')
    return `重新跑 Codex 授权？\n\n${email}\n\n按实际验证要求使用邮箱 OTP（自动收）。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑会在后台进行，完成后状态自动更新。`;
  if (name === 'stopSelectedCodex')
    return `确定停止选中的 ${ids.length} 个账号的 Codex 补跑吗？\n\n会向正在补跑的任务发送停止信号，并将状态标记为“已停止”；未在补跑的账号会自动跳过。`;
  if (name === 'retrySelectedCodex')
    return `批量补跑选中的 ${ids.length} 个账号 Codex 授权？\n\n并发线程数：${operationWorkers}\n\n按实际验证要求使用邮箱 OTP。手机接码仅在开关开启且遇到手机验证时使用；关闭后遇到手机验证会报错退出。\n\n补跑中和已废号账号会自动跳过。`;
  if (name === 'uploadSelectedCodexSub2')
    return `确定上传选中的 ${ids.length} 个账号的 Codex OAuth 凭证到 sub2api 吗？\n\n未完成 Codex OAuth 的账号会自动跳过。`;
  return `确定为${ids.length === 1 ? `账号 #${id}` : `选中的 ${ids.length} 个账号`}${ids.length === 1 ? retryLabel || '重跑原注册任务' : '重跑原注册任务'}吗？\n\n复用原注册记录，按当前进度重跑或补齐缺失步骤。正在执行、已完成或没有原任务的账号会显示对应结果。`;
}
