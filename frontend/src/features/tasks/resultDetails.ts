import type { OperationTask } from '../../api/tasks';
import { shortErrorLabel } from '../../shared/errorLabels';
import { errorText, record, resultDetails } from './presentation';
import { diagnosticFacts, reasonLabel } from './diagnostic';
import { abnormalAction, confirmedSuccess, list, text } from './resultSummaryShared';
import { planCheckBusinessDetails } from './planCheckResultSummary';

/** 业务详情只读取已知结果字段，不展开完成消息、任意 JSON 或凭据。 */
export function businessDetails(task: OperationTask): string[] {
  const r = record(task.result_summary);
  const businessTask = { ...task, error_message: undefined, error_info: undefined, error_code: undefined };
  if (task.task_type === 'plan_check') return planCheckBusinessDetails(task, businessTask);
  if (task.task_type === 'c2a_scan' || task.task_type === 'sub2api_scan') {
    const counters: [string, string, string][] = [
      ['remote_errors', '异常', ' 条'],
      ['accounts', '账号数', ''],
      ['processed', '已处理', ''],
      ['refresh_queued', '刷新入队', ''],
      ['sync_queued', '同步入队', ''],
    ];
    if (task.task_type === 'sub2api_scan') counters.push(['reauth_queued', '重新授权入队', '']);
    const parts = counters.flatMap(([key, label, unit]) =>
      typeof r[key] === 'number' && Number.isSafeInteger(r[key]) && Number(r[key]) >= 0
        ? [`${label} ${r[key]}${unit}`]
        : [],
    );
    const reasons = Array.isArray(r.reasons)
      ? list(r.reasons)
      : Object.entries(record(r.reasons)).map(([code, count]) => ({ code, count }));
    for (const { code, count } of reasons) {
      if (
        typeof code !== 'string' ||
        !/^[a-z0-9_.-]{1,100}$/i.test(code) ||
        typeof count !== 'number' ||
        !Number.isSafeInteger(count) ||
        count <= 0
      )
        continue;
      const label = shortErrorLabel({ cause_code: code });
      parts.push(`${label === shortErrorLabel() ? code : label} ${count}`);
    }
    return parts;
  }
  if (
    (task.task_type === 'email_change' &&
      r.email_change_confirmed === true &&
      typeof record(r.post_change_live_check).accepted === 'boolean') ||
    (task.task_type === 'codex_retry' &&
      r.ok === true &&
      ['success', 'failed', 'cancelled'].includes(text(record(r.sub2api_sync).status))) ||
    (task.task_type === 'codex_token_refresh' && r.ok === true && r.sub2_sync === 'failed')
  )
    return [resultDetails(businessTask)];
  if (
    task.task_type === 'sub2api_manual_upload' &&
    r.uploaded === true &&
    (task.status !== 'success' || r.ok === false)
  )
    return ['上传已完成，回写待确认'];
  return [];
}

/** 业务结果与有效诊断独立合并，诊断状态不抑制套餐等具体结果。 */
export function taskResultDetails(task: OperationTask): string[] {
  const parts = businessDetails(task),
    diagnostic = task.diagnostic;
  if (
    task.diagnostic_state === 'ready' &&
    diagnostic &&
    (diagnostic.primary ||
      diagnostic.issues.length ||
      diagnostic.actions.some(abnormalAction) ||
      !confirmedSuccess(task))
  ) {
    parts.push(
      ...[diagnostic.primary, ...diagnostic.issues].flatMap((issue) =>
        issue ? [reasonLabel(issue.reason_code)] : [],
      ),
      ...diagnosticFacts(diagnostic),
    );
  }
  const info = task.error_info;
  if (info?.summary || info?.cause_summary || task.error_message)
    parts.push(errorText(info, task.error_message));
  parts.push(
    ...[
      task.error_message,
      task.error_code,
      info?.display_code,
      info?.cause_display_code,
      info?.code,
      info?.cause_code,
    ].filter((value): value is string => typeof value === 'string' && !!value),
  );
  if (task.diagnostic_state === 'stale' && (parts.length || !confirmedSuccess(task)))
    parts.push('诊断已过期，来源已变化，待重新核对');
  return [...new Set(parts.filter(Boolean))];
}
