import type { ButlerBatch, ButlerPreview } from './contracts';
import { availabilityLabels, butlerErrors, waitingLabels } from './butlerLabels';

export const isSuccessfulBatchStatus = (value?: string) =>
  ['completed', 'succeeded', 'done'].includes(value || '');

export const isRunningBatchStatus = (value?: string) =>
  ['pending', 'queued', 'running', 'processing'].includes(value || '');

export const batchRevision = (batch: ButlerBatch) =>
  JSON.stringify([
    batch.updated_at,
    batch.status,
    batch.imported,
    batch.pending,
    batch.submitting,
    batch.unknown,
    batch.failed,
    batch.error_code,
    batch.blocked_by,
  ]);

export function formatBatchTitle(
  batch: ButlerBatch | null,
  busy: boolean,
  resumePending: string | null,
): string {
  if (resumePending) return '正在恢复原批次';
  if (!batch) return busy ? '正在提交导入' : '导入请求响应缺失';
  const labels: Record<string, string> = {
    pending: '等待导入',
    queued: '等待导入',
    running: '正在导入',
    processing: '正在导入',
    partial: batch.can_retry ? '部分完成，可继续原批次' : '本批次已结束（部分失败）',
    partial_success: batch.can_retry ? '部分成功，可继续原批次' : '本批次已结束（部分成功）',
    completed: '导入完成',
    succeeded: '导入完成',
    done: '导入完成',
    failed: '导入失败',
    rejected: '导入未开始',
    unknown: '导入失败',
    cancelled: '本批次已终止',
  };
  return labels[batch.status] || '状态记录缺失';
}

export function formatBatchDetails(
  batch: ButlerBatch | null,
  isRunning: boolean,
  resumePending: string | null,
): string {
  if (!batch) return '可以关闭窗口，已保存原请求；重新打开后可恢复结果。';
  const lines = [
    batch.status === 'cancelled'
      ? '已停止后续导入。已导入邮箱、原租约和失败记录均保留；已发出的请求仍会保存结果。'
      : isRunning || resumePending
        ? '可以关闭窗口，导入会在后台继续；刷新页面也能恢复。'
        : batch.can_retry
          ? '可继续原批次处理剩余邮箱，已导入的邮箱会保留。'
          : '已导入的邮箱已加入本地库存，可以关闭窗口或新建导入。',
  ];
  for (const code of batch.blocked_by || []) lines.push(waitingLabels[code] || `等待准入（${code}）`);
  if (batch.error_code) lines.push(`${butlerErrors[batch.error_code] || '批次异常'}（${batch.error_code}）`);
  for (const [code, count] of Object.entries(batch.error_counts || {}))
    lines.push(`${butlerErrors[code] || '处理异常'}（${code}）：${count} 个`);
  if (batch.internal_unknown_count)
    lines.push(
      `原请求仍有 ${batch.internal_unknown_count} 个待核实回执，保留原批次恢复；内部状态：${batch.internal_status || '未记录'}。`,
    );
  return lines.join('\n');
}

export function formatPreviewAvailability(data: ButlerPreview | null): string {
  if (!data) return '';
  const reasons = Object.entries(availabilityLabels)
    .filter(
      ([key]) =>
        Number.isSafeInteger(data.availability_buckets?.[key]) &&
        Number(data.availability_buckets?.[key]) > 0,
    )
    .map(([key, label]) => `${label} ${data.availability_buckets![key]} 个`);
  return `当前可用 ${Number(data.available || 0)} 个 · 本次可导入 ${Number(data.selected || 0)} 个。${reasons.length ? `${Number.isSafeInteger(data.resource_total) ? `当前查询范围 ${data.resource_total} 个` : '当前查询范围'}：${reasons.join(' · ')}。` : ''}Butler“未租用”不等于可用于 OpenAI。查询不占用库存；确认后由 Butler 分配地址，导入时再核对本地占用。`;
}
