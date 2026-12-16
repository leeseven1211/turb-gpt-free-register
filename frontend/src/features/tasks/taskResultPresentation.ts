import type { OperationTask } from '../../api/tasks';
import { shortErrorLabel } from '../../shared/errorLabels';
import { diagnosticLocation } from './diagnostic';
import { label } from './taskLabels';
import { admissionText, errorText, isActive, record, rows } from './taskPresentationUtils';
import { planResult, planResultDetails } from './planCheckPresentation';

export { planResult };

function resultValue(task: OperationTask, compact = false): unknown {
  const status = String(task.status || '');
  if (status === 'queued') return admissionText(task) ? admissionText(task) : '等待执行';
  if (status === 'running') return '执行中';
  const result = record(task.result_summary);
  if (task.error_message) return errorText(task.error_info, task.error_message);
  if (task.task_type === 'registration' || task.task_type === 'registration_resume') {
    return label('target_status', task.target_status) || '注册执行已结束';
  }
  if (task.task_type === 'plan_check') return planResult(result, status, compact);
  if (task.task_type === 'live_check' || task.task_type === 'token_refresh')
    return result.ok ? '账号正常' : task.task_type === 'token_refresh' ? 'AT 刷新失败' : '查活失败';
  if (task.task_type === 'email_change') {
    if (result.email_change_confirmed) {
      return record(result.post_change_live_check).accepted
        ? '邮箱已换绑 · AT 刷新已排队'
        : '邮箱已换绑 · AT 刷新待处理';
    }
    return result.message || result.status || '邮箱换绑未完成';
  }
  if (
    [
      'account_setup_retry',
      'password_setup',
      'password_change',
      'password_reset_required',
      'twofa_setup',
      'twofa_change',
      'account_completion',
    ].includes(task.task_type)
  )
    return result.ok ? result.message || '账号配置操作已完成' : result.message || '账号配置操作失败';
  if (task.task_type === 'codex_retry') {
    if (result.ok) {
      const syncStatus = record(result.sub2api_sync).status;
      if (syncStatus === 'success') return '授权成功 · sub2api 已启用';
      if (syncStatus === 'failed') return '授权成功 · sub2api 同步失败';
      if (syncStatus === 'cancelled') return '授权成功 · sub2api 同步已停止';
      return result.credential_confirmed ? '授权成功 · 凭证已确认' : '授权成功';
    }
    if (['attention_required', 'request_unknown'].includes(String(result.status)))
      return '授权失败 · 未取得有效凭据';
    return result.message || result.status || '补跑失败';
  }
  if (task.task_type === 'codex_token_refresh') {
    if (!result.ok) return 'OAuth Token 刷新失败';
    return result.sub2_sync === 'failed' ? 'Token 已刷新 · sub2 同步失败' : 'OAuth Token 已刷新';
  }
  if (task.task_type === 'c2a_session_reimport')
    return result.ok
      ? result.message || 'C2A AT 已从本地重新导入'
      : result.error_code || result.message || 'C2A 重新导入失败，请查看任务日志';
  if (task.task_type === 'sub2api_manual_upload')
    return result.ok
      ? '手动上传 Sub2API 已完成'
      : result.error_code || result.message || '手动上传失败，请查看任务日志';
  if (task.task_type === 'c2a_scan') {
    if (status !== 'success')
      return errorText(
        task.error_info,
        result.error_code || result.message || 'C2A 异常扫描未完成，请查看任务日志',
      );
    const parts = result.continuation_only
      ? ['C2A 修复接续检查已完成']
      : ['C2A 异常扫描已完成', `异常 ${result.remote_errors ?? 0} 条`];
    parts.push(`刷新入队 ${result.refresh_queued ?? 0}`, `同步入队 ${result.sync_queued ?? 0}`);
    const reasonEntries = Array.isArray(result.reasons)
      ? rows(result.reasons)
      : Object.entries(record(result.reasons)).map(([code, count]) => ({ code, count }));
    const reasons = reasonEntries.flatMap(({ code, count }) => {
      if (
        typeof code !== 'string' ||
        !/^[a-z0-9_.-]{1,100}$/i.test(code) ||
        !Number.isSafeInteger(count) ||
        Number(count) <= 0
      )
        return [];
      const label = shortErrorLabel({ cause_code: code });
      return [`${label === shortErrorLabel() ? code : label} ${count}`];
    });
    if (reasons.length) parts.push(reasons.join('、'));
    return parts.join(' · ');
  }
  if (task.task_type === 'sub2api_scan')
    return status === 'success'
      ? 'Sub2API 异常扫描已完成'
      : result.error_code || result.message || '扫描未完成，请查看任务日志';
  return Object.keys(result).length ? JSON.stringify(result) : '-';
}

export function resultText(task: OperationTask, compact = false): string {
  return String(resultValue(task, compact));
}

/** 失败步骤优先使用诊断证据，保留历史 MFA 归因纠正。 */
export function failureStageText(task: OperationTask): string {
  if (isActive(task)) return '';
  if (task.diagnostic_state === 'stale') return '失败位置待重新核对';
  if (task.diagnostic_state === 'ready') {
    const location = diagnosticLocation(task.diagnostic?.primary?.location, (value) => label('stage', value));
    if (location) return `停止于 ${location}`;
    return task.status === 'success' ? '' : '失败位置未记录';
  }
  const summary = record(task.result_summary),
    diagnostics = record(summary.auth_diagnostics);
  const reported = String(task.failure_stage || summary.failure_stage || '');
  const operation =
    diagnostics.operation === 'password_email_fallback' ? diagnostics.cause_operation : diagnostics.operation;
  const mfa =
    ['token_refresh', 'live_check'].includes(task.task_type) &&
    task.status !== 'success' &&
    ['login_password', 'email_otp'].includes(reported) &&
    ['mfa_verify', 'mfa_issue_challenge'].includes(String(operation));
  const classified = task.error_info?.stage;
  const stage = mfa
    ? 'mfa_challenge'
    : classified && !['unknown', 'complete', 'result', 'event', 'queued'].includes(classified)
      ? classified
      : reported;
  if (!stage) return '';
  const title =
    stage === reported && task.failure_stage_label
      ? task.failure_stage_label
      : label('stage', stage.replace(/_result$/, ''));
  return `失败于 ${title}`;
}

/** 列表展开保留全部国家与优惠证据，摘要不会代替诊断详情。 */
export function resultDetails(task: OperationTask): string {
  if (task.task_type !== 'plan_check') return resultText(task);
  return planResultDetails(task, resultText(task));
}
