import type { OperationTask } from '../../api/tasks';
import { taskWaitingLabel } from './statusDisplay';
import { teamWaitPresentation } from './teamWaitPresentation';
import { record } from './presentation';
import { diagnosticSummary } from './diagnostic';
import {
  confirmedSuccess,
  failed,
  hasSpecificError,
  summary,
  taskCompletionLabels,
  text,
  unconfirmed,
  waitingLabels,
  type ResultTone,
  type TaskResultSummary,
} from './resultSummaryShared';
import { planSummary } from './planCheckResultSummary';
import { businessDetails, taskResultDetails } from './resultDetails';

export type { ResultTone, TaskResultSummary };
export { taskCompletionLabels, taskResultDetails };

/**
 * 列表专用的语义短摘要：默认可见文字总计不超过 10 个 Unicode 字符。
 * errorLabel 来自共享错误目录；原始日志、错误码、国家明细只在详情中展示。
 * 不使用字符串截断或自由文本猜测结果，不改变任务的执行/重跑判定。
 */
function projectedSummary(task: OperationTask, errorLabel: string): TaskResultSummary {
  const diagnostic = diagnosticSummary(task);
  if (diagnostic) return diagnostic;
  const r = record(task.result_summary),
    status = text(task.status),
    kind = task.task_type;
  // Reject an unregistered long label at the boundary rather than silently cutting its meaning.
  const error = errorLabel && [...errorLabel].length <= 10 ? errorLabel : '执行异常';
  if (task.debug_pause) return summary('调试已暂停', 'warning');
  const teamWait = teamWaitPresentation(task);
  if (teamWait) return summary(teamWait.label, 'warning');
  if (['queued', 'pending'].includes(status)) {
    const reason = task.admission_wait_reasons?.[0]?.code || task.admission_wait_reason || '';
    return summary(waitingLabels[String(reason)] || '等待执行', 'warning');
  }
  if (status === 'waiting') {
    const reason = task.admission_wait_reasons?.[0]?.code || task.admission_wait_reason || '';
    return summary(waitingLabels[String(reason)] || taskWaitingLabel(task), 'warning');
  }
  if (status === 'running') return summary('执行中', 'active');
  if (['stopping', 'cancelling'].includes(status)) return summary('正在停止', 'warning');
  if (status === 'settling') return summary('正在收尾', 'active');
  if (kind === 'email_change' && r.email_change_confirmed === true)
    return summary(
      '邮箱已换绑',
      'success',
      record(r.post_change_live_check).accepted ? '刷新已排队' : '刷新待处理',
    );
  if (kind === 'codex_retry' && r.ok === true) {
    const sync = text(record(r.sub2api_sync).status);
    if (sync === 'failed') return summary('授权成功', 'warning', '同步失败');
    if (sync === 'cancelled') return summary('授权成功', 'warning', '同步已停止');
    if (sync === 'success') return summary('授权成功', 'success', '同步已完成');
    return summary('授权成功', 'success', r.credential_confirmed === true ? '凭证已确认' : undefined);
  }
  if (kind === 'codex_token_refresh' && r.ok === true)
    return summary(
      '令牌已刷新',
      r.sub2_sync === 'failed' ? 'warning' : 'success',
      r.sub2_sync === 'failed' ? '同步失败' : undefined,
    );
  if (kind === 'sub2api_manual_upload' && r.uploaded === true && (status !== 'success' || r.ok === false))
    return summary('上传已完成', 'warning', '回写待确认');
  if (kind === 'sub2api_sync' && r.superseded === true) return summary('新凭证已接续');
  if (kind === 'plan_check') return planSummary(task, error);
  if (status === 'cancelled') return summary('已取消');
  if (['stopped', 'interrupted'].includes(status)) return summary('执行已中断', 'warning');
  if (hasSpecificError(task)) return summary(error, 'danger');
  if (
    unconfirmed.has(status) ||
    unconfirmed.has(text(task.internal_status)) ||
    unconfirmed.has(text(r.status))
  )
    return summary('结果待确认', 'warning');
  if (['deactivated', 'account_deactivated'].includes(text(task.target_status)) || status === 'deactivated')
    return summary('账号已停用', 'danger');
  const scan = kind === 'sub2api_scan' || kind === 'c2a_scan';
  if (task.error_message || task.error_info || failed.has(status) || (!scan && r.ok === false))
    return summary(error, 'danger');
  if (status === 'partial_success') return summary('部分完成', 'warning');
  if (scan) {
    if (status !== 'success') return summary('扫描未完成', 'warning');
    return summary(
      kind === 'c2a_scan' && r.continuation_only === true ? '接续检查完成' : taskCompletionLabels[kind]!,
      'success',
    );
  }
  if (kind === 'registration' || kind === 'registration_resume') {
    const target = (
      {
        account_available: '账号可用',
        email_verification_pending: '邮箱待验证',
        credential_valid: '凭证有效',
        credential_pending_confirmation: '凭证待确认',
        not_created: '账号未创建',
        in_progress: '账号处理中',
      } as Record<string, string>
    )[text(task.target_status)];
    if (target)
      return summary(
        target,
        ['account_available', 'credential_valid'].includes(text(task.target_status)) ? 'success' : 'warning',
      );
  }
  if (kind === 'live_check' && r.ok === true) return summary('账号正常', 'success');
  if (kind === 'token_refresh' && r.ok === true) return summary('令牌已刷新', 'success');
  if (status === 'success' || r.ok === true)
    return summary(taskCompletionLabels[kind] || '任务已完成', 'success');
  return summary('结果未记录');
}

/** 普通成功只显示成功，有具体业务结果或异常时保留原有语义。 */
export function taskResultSummary(task: OperationTask, errorLabel = '执行异常'): TaskResultSummary {
  const successful = confirmedSuccess(task);
  const source: OperationTask =
    task.diagnostic_state === 'stale' && successful
      ? { ...task, diagnostic_state: 'legacy', diagnostic: null }
      : task;
  const result = projectedSummary(source, errorLabel);
  return successful && result.tone === 'success' && !businessDetails(task).length
    ? summary('成功', 'success')
    : result;
}
