import type { OperationTask, OperationRun, ErrorInfo, TaskAction } from '../../api/tasks';

export function formatDuration(value: unknown): string {
  if (value == null || !Number.isFinite(Number(value))) return '—';
  const ms = Math.max(0, Number(value));
  if (ms < 1000) return `${Math.round(ms)} 毫秒`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)} 秒`;
  const seconds = Math.floor(ms / 1000);
  return seconds < 3600
    ? `${Math.floor(seconds / 60)} 分 ${seconds % 60} 秒`
    : `${Math.floor(seconds / 3600)} 小时 ${Math.floor((seconds % 3600) / 60)} 分`;
}

export function errorText(info: ErrorInfo | null | undefined, raw: unknown = ''): string {
  const summary = String(info?.summary || raw || '错误原因未记录');
  const cause = String(info?.cause_summary || '').trim();
  return cause && !summary.includes(cause) ? `${summary} · ${cause}` : summary;
}

export function isActive(task: Pick<OperationTask, 'status'>): boolean {
  return ['queued', 'running', 'stopping', 'cancelling', 'settling', 'waiting'].includes(String(task.status));
}

export function canRetry(task: OperationTask): boolean {
  const summary = record(task.result_summary);
  const deactivated =
    task.status === 'deactivated' ||
    ['deactivated', 'account_deactivated'].includes(String(task.target_status)) ||
    ['status', 'requested_status'].some((key) => summary[key] === 'deactivated');
  return !isActive(task) && !deactivated && !!task.next_actions?.length;
}

const runtimeAccountControlTypes = new Set([
  'account_setup_retry',
  'password_setup',
  'password_change',
  'password_reset_required',
  'twofa_setup',
  'twofa_change',
]);

function supportsTaskControl(task: OperationTask): boolean {
  return (
    task.source_system === 'native_operations' ||
    (task.source_system === 'webui_runtime' && runtimeAccountControlTypes.has(String(task.task_type)))
  );
}

export function canTerminate(task: OperationTask): boolean {
  return supportsTaskControl(task) && isActive(task) && task.status !== 'queued';
}

export function canStop(task: OperationTask): boolean {
  return supportsTaskControl(task) && isActive(task);
}

export function eligible(task: OperationTask, action: TaskAction): boolean {
  return action === 'retry'
    ? canRetry(task)
    : action === 'cancel'
      ? task.status === 'queued'
      : action === 'delete'
        ? !isActive(task)
        : canTerminate(task);
}

export function statusTone(value: unknown): string {
  const status = String(value);
  if (['success', 'completed', 'account_available', 'credential_valid'].includes(status)) return 'success';
  if (
    [
      'failed',
      'attention_required',
      'request_unknown',
      'manual_reconcile',
      'deactivated',
      'account_deactivated',
    ].includes(status)
  )
    return 'danger';
  if (['running', 'in_progress'].includes(status)) return 'active';
  if (['queued', 'waiting', 'partial_success', 'stopping', 'cancelling', 'settling'].includes(status))
    return 'warning';
  return 'neutral';
}

export function record(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

export const rows = (value: unknown): Record<string, unknown>[] =>
  Array.isArray(value) ? value.map(record) : [];

export function admissionText(task: OperationTask | OperationRun): string {
  const reasons = task.admission_wait_reasons?.length
    ? task.admission_wait_reasons
    : task.admission_wait_reason
      ? [{ code: task.admission_wait_reason }]
      : [];
  const names: Record<string, string> = {
    executor_capacity: '等待执行承载空位',
    resource_capacity: '等待业务资源空位',
    global_capacity: '等待全局空位',
    type_capacity: '等待本类空位',
    batch_paused: '等待批次继续',
    batch_capacity: '等待当前批次空位',
    account_busy: '账号正由其他任务使用',
    not_due: '等待下次查询',
    execution_active: '上一执行仍在退出或清理',
    fairness_turn: '等待公平调度轮次',
    concurrency_policy_migration_required: '等待配置并发迁移策略',
    scheduler_store_unavailable: '调度存储暂不可用',
    permit_owner_lost: '执行许可归属已变化',
  };
  return reasons
    .map((reason) => {
      const known = names[String(reason.code)];
      const occupied = record(reason).occupied;
      const limit = record(reason).limit;
      return known
        ? known + (occupied != null && limit != null ? `（${occupied}/${limit}）` : '')
        : `调度等待原因未登记（${reason.code || '缺少原因代码'}）`;
    })
    .join('；');
}
