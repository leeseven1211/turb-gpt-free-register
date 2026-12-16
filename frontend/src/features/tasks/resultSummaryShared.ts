import type { DiagnosticActionFact, OperationTask } from '../../api/tasks';
import { shortErrorLabel } from '../../shared/errorLabels';
import { record } from './presentation';

export type ResultTone = 'success' | 'warning' | 'danger' | 'neutral' | 'active';
export interface TaskResultSummary {
  label: string;
  secondary?: string;
  tone: ResultTone;
}

export const summary = (
  label: string,
  tone: ResultTone = 'neutral',
  secondary?: string,
): TaskResultSummary => ({
  label,
  ...(secondary ? { secondary } : {}),
  tone,
});

export const list = (value: unknown) => (Array.isArray(value) ? value.map(record) : []);
export const text = (value: unknown) => String(value || '').toLowerCase();

export const unconfirmed = new Set([
  'unknown',
  'request_unknown',
  'attention_required',
  'manual_reconcile',
  'unconfirmed',
  'password_confirmation_pending',
  'credential_pending_confirmation',
]);

export const failed = new Set(['failed', 'error', 'deactivated']);

export function abnormalAction(action: DiagnosticActionFact): boolean {
  return (
    action.response === 'not_received' ||
    ['confirmed_failure', 'unconfirmed'].includes(action.business_result) ||
    action.local_result === 'save_failed'
  );
}

export function hasPromotionResult(r: Record<string, unknown>): boolean {
  return (
    list(r.account_promotions).some((item) => item.plan && item.kind) ||
    [
      'plus_promo_kind',
      'plus_promo_eligible',
      'plus_trial_eligible',
      'plus_discount_eligible',
      'plus_promo_discount_percentage',
      'plus_trial_discount_percentage',
    ].some((key) => r[key] != null)
  );
}

export function confirmedSuccess(task: OperationTask): boolean {
  const r = record(task.result_summary),
    diagnostic = task.diagnostic_state === 'ready' ? task.diagnostic : null;
  return (
    task.status === 'success' &&
    !task.error_message &&
    !task.error_code &&
    !task.error_info &&
    !unconfirmed.has(text(task.internal_status)) &&
    !unconfirmed.has(text(r.status)) &&
    !failed.has(text(r.status)) &&
    ![
      'not_created',
      'email_verification_pending',
      'credential_pending_confirmation',
      'in_progress',
      'deactivated',
      'account_deactivated',
    ].includes(text(task.target_status)) &&
    (!diagnostic ||
      (!diagnostic.primary && !diagnostic.issues.length && !diagnostic.actions.some(abnormalAction)))
  );
}

export function hasSpecificError(task: OperationTask): boolean {
  // Follow the backend classifier: a confirmed cause can coexist with an unknown
  // remote outcome. Missing receipts/diagnostics are not evidence of that cause.
  const info = task.error_info;
  if (!info) return false;
  for (const field of ['cause_code', 'code'] as const) {
    const code = text(info[field]).trim();
    if (!code) continue;
    if (
      unconfirmed.has(code) ||
      ['unknown.unclassified', 'task.pending'].includes(code) ||
      /(?:_receipt_missing|_failure_diagnostics_missing|_evidence_missing|_unconfirmed|_request_unknown|\.confirmation|\.safety)$/.test(
        code,
      )
    )
      return false;
    if (shortErrorLabel({ [field]: code }) !== shortErrorLabel()) return true;
  }
  return false;
}

export const waitingLabels: Record<string, string> = {
  executor_capacity: '等待执行空位',
  resource_capacity: '等待资源空位',
  global_capacity: '等待全局空位',
  type_capacity: '等待本类空位',
  batch_paused: '等待批次继续',
  batch_capacity: '等待批次空位',
  account_busy: '等待账号空闲',
  not_due: '等待下次查询',
  execution_active: '等待执行退出',
  fairness_turn: '等待调度轮次',
  concurrency_policy_migration_required: '并发配置待迁移',
  scheduler_store_unavailable: '调度存储异常',
  permit_owner_lost: '执行许可变更',
};

/** 已登记任务的完成用语；它只描述操作完成，不推断远端状态。 */
export const taskCompletionLabels: Record<string, string> = {
  registration: '注册完成',
  registration_resume: '续注册完成',
  twofa_retry: '验证配置完成',
  account_setup_retry: '账号配置完成',
  password_setup: '密码已补齐',
  password_change: '密码已修改',
  password_reset_required: '登录后密码已重置',
  twofa_setup: '双重验证已设',
  twofa_change: '双重验证已改',
  account_completion: '账号已补全',
  email_change: '换绑已完成',
  codex_retry: '授权已完成',
  codex_token_refresh: '令牌刷新完成',
  sub2api_sync: '凭证同步完成',
  sub2api_manual_upload: '凭证上传完成',
  sub2api_scan: '异常扫描完成',
  live_check: '查活完成',
  token_refresh: '刷新完成',
  plan_check: '套餐查询完成',
  c2a_session_reimport: '令牌导入完成',
  c2a_scan: '异常扫描完成',
  sentinel_maintenance_check: '维护检查完成',
  bulk_mutation: '批量操作完成',
  task_terminate_bulk: '批量终止完成',
  sales_sync: '销售联动完成',
};
