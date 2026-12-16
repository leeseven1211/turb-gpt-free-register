import type { RegistrationBatchSummary, RegistrationJob } from '../../api/registration';
import type { OperationTask } from '../../api/tasks';
import { shortErrorLabel } from '../../shared/errorLabels';
import { dateTimeLines } from '../../shared/time';
import { diagnosticSummary } from '../tasks/diagnostic';
import { formatDateTime, formatDuration } from '../tasks/presentation';
import { object, text } from '../tasks/detail/model';

export type Filter = 'all' | 'success' | 'failed' | 'running' | 'queued' | 'other';

export type BatchAction = 'stopBatch' | 'cancelBatch' | 'retryBatch';

export const filters: { key: Filter; label: string }[] = [
  { key: 'all', label: '全部' },
  { key: 'success', label: '成功' },
  { key: 'failed', label: '失败' },
  { key: 'running', label: '运行' },
  { key: 'queued', label: '排队' },
  { key: 'other', label: '其他' },
];

export const status = (job: RegistrationJob) => job.display_status || job.status || '';

export function category(job: RegistrationJob): Exclude<Filter, 'all'> {
  const value = status(job);
  if (value === 'success' || value === 'failed') return value;
  if (['running', 'stopping'].includes(value)) return 'running';
  if (['pending', 'queued', 'waiting'].includes(value)) return 'queued';
  return 'other';
}

export const duration = (start: unknown, end: unknown, currentTime?: number) => {
  const endTime = end ? Date.parse(text(end)) : (currentTime ?? NaN);
  const elapsed = endTime - Date.parse(text(start));
  return Number.isFinite(elapsed) && elapsed >= 0 ? formatDuration(elapsed) : '';
};

export const formatCount = (value: number) => value.toLocaleString('zh-CN');

export const failure = (job: RegistrationJob) => object(object(job.progress).failure);

export function rowTime(value?: string | null) {
  if (!value || !Number.isFinite(Date.parse(value))) return null;
  const { text: date, secondary: time } = dateTimeLines(value);
  return { label: time ? `${date.slice(5)} ${time}` : date, full: time ? `${date} ${time}` : date };
}

export function rowResult(job: RegistrationJob, tone: Exclude<Filter, 'all'>) {
  const normalized = diagnosticSummary({ ...job, task_type: 'registration' } as OperationTask);
  if (normalized) return [normalized.label, normalized.secondary].filter(Boolean).join(' · ');
  if (tone === 'failed' || status(job) === 'partial_success') {
    const short = job.error_info ? shortErrorLabel(object(job.error_info)) : '';
    const stage = text(failure(job).label);
    if (short && short !== '执行异常') return short;
    if (stage && Array.from(stage).length <= 10) return stage;
    return short || '执行异常';
  }
  if (tone === 'running' || tone === 'queued') return text(object(object(job.progress).current).label);
  return '';
}

// 诊断文本若为 JSON 或对象则格式化缩进，避免长单行撑乱详情面板。
export function isStructuredDiagnostic(value: unknown): boolean {
  if (value && typeof value === 'object') return true;
  if (typeof value !== 'string') return false;
  const trimmed = value.trim();
  return (
    (trimmed.startsWith('{') && trimmed.endsWith('}')) ||
    (trimmed.startsWith('[') && trimmed.endsWith(']')) ||
    trimmed.length > 140 ||
    trimmed.includes('\n')
  );
}

export function formatDiagnostic(value: unknown): string {
  if (value == null) return '';
  if (typeof value === 'object') {
    try {
      return JSON.stringify(value, null, 2);
    } catch {
      return String(value);
    }
  }
  const raw = String(value);
  const trimmed = raw.trim();
  if (
    (trimmed.startsWith('{') && trimmed.endsWith('}')) ||
    (trimmed.startsWith('[') && trimmed.endsWith(']'))
  ) {
    try {
      return JSON.stringify(JSON.parse(trimmed), null, 2);
    } catch {
      return raw;
    }
  }
  return raw;
}

export function optionLabel(batch: RegistrationBatchSummary) {
  const counts = batch.status_counts || {};
  const running = Number(counts.running || 0) + Number(counts.stopping || 0);
  const pending = Number(counts.pending || 0);
  const date = batch.created_at
    ? formatDateTime(batch.created_at).replace(/:\d{2}$/, '')
    : String(batch.batch_id);
  const partial = Number(counts.partial_success || 0);
  const state =
    running || pending
      ? `运行 ${running} / 等待 ${pending}`
      : [
          `成功 ${counts.success || 0}`,
          ...(partial ? [`部分 ${partial}`] : []),
          `失败 ${counts.failed || 0}`,
        ].join(' / ');
  return `${date} · ${state}`;
}
