import type { SalesShop } from '../../api/sales';

export function syncError(shop: SalesShop): string {
  return shop.error_code === 'shop_auth_invalid'
    ? '商户授权已失效，请更新 Token 后检查连接，再重新同步。'
    : shop.error_message || `同步失败（${shop.error_code}）`;
}

export function syncTime(value: string | null): string {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '尚未成功同步';
}

export function jobActionLabel(value: string): string {
  return (
    ({ sync: '同步店铺', list: '上架商品', sales_sync: '销售同步' } as Record<string, string>)[value] ||
    value ||
    '销售任务'
  );
}

export function jobStatusLabel(value: string): string {
  return (
    (
      {
        queued: '排队中',
        waiting: '等待中',
        running: '执行中',
        settling: '收口中',
        success: '已完成',
        completed: '已完成',
        failed: '失败',
        partial_success: '部分成功',
        interrupted: '已中断',
        cancelling: '停止中',
        cancelled: '已取消',
        stopped: '已停止',
        for_sale: '待售',
        listed: '已上架',
        sold: '已售出',
        archived: '已归档',
      } satisfies Record<string, string>
    )[value] ||
    value ||
    '待确认'
  );
}

export function jobSummary(value: unknown): string {
  const summary = (value && typeof value === 'object' && !Array.isArray(value) ? value : {}) as Record<
    string,
    unknown
  >;
  const items = Array.isArray(summary.items) ? (summary.items as Array<Record<string, unknown>>) : [];
  const number = (key: string) =>
    typeof summary[key] === 'number' && Number.isFinite(summary[key]) ? Number(summary[key]) : null;
  const total = number('total') ?? items.length;
  const success =
    number('success_count') ??
    items.filter((item) =>
      ['success', 'completed', 'listed', 'sold', 'archived'].includes(String(item.status || '')),
    ).length;
  const failed =
    number('failed_count') ??
    items.filter(
      (item) => Boolean(item.error_code) || ['failed', 'error'].includes(String(item.status || '')),
    ).length;
  const archived = number('archived_count');
  const archiveFailed = number('archive_failed_count');
  const parts = [`共 ${total} 项`, `成功 ${success} 项`, `失败 ${failed} 项`];
  if (archived != null || archiveFailed != null) {
    parts.push(`已归档 ${archived ?? 0} 项`, `归档失败 ${archiveFailed ?? 0} 项`);
  }
  return parts.join('，');
}

export function jobItems(value: unknown): Array<Record<string, unknown>> {
  const job = (value && typeof value === 'object' ? value : {}) as Record<string, unknown>;
  const summary = job.result_summary;
  if (
    summary &&
    typeof summary === 'object' &&
    !Array.isArray(summary) &&
    Array.isArray((summary as Record<string, unknown>).items)
  ) {
    return (summary as Record<string, unknown>).items as Array<Record<string, unknown>>;
  }
  if (Array.isArray(summary)) return summary as Array<Record<string, unknown>>;
  if (Array.isArray(job.items)) return job.items as Array<Record<string, unknown>>;
  return [];
}
