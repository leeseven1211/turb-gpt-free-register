import type { AccountActionContext } from './useAccounts';

export interface SalesAddResponseItem {
  account_id?: unknown;
  status?: unknown;
  error_code?: unknown;
  message?: unknown;
}

export interface SalesAddResponse {
  ok?: boolean;
  error?: string;
  items?: SalesAddResponseItem[];
  success_count?: number;
  failed_count?: number;
}

export interface SalesActionDependencies {
  request(path: string, options?: RequestInit): Promise<unknown>;
  notify(message: string): void;
  removeAcknowledgedSelection(ids: readonly string[], context: AccountActionContext): void;
  openSales?: () => void | Promise<unknown>;
}

/** 将勾选的本地账号加入贩卖区，只从选区移除确认入池的账号并切到贩卖区。 */
export async function addSelectedAccountsToSales(
  context: AccountActionContext,
  deps: SalesActionDependencies,
): Promise<unknown> {
  if (!Array.isArray(context?.accountIds)) {
    throw new Error('账号动作上下文不可用，请刷新后重试');
  }
  const ids = context.accountIds.map(Number);
  if (!ids.length) {
    deps.notify('请先选择账号');
    return;
  }
  const result = (await deps.request('/api/sales/items/add', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source_id: 'local', account_ids: ids }),
  })) as SalesAddResponse;
  if (result?.ok !== true || !Array.isArray(result.items)) {
    throw new Error(result?.error || '加入贩卖区的回执无效');
  }
  const requested = new Set(context.accountIds.map(String));
  const acknowledged = [
    ...new Set(
      result.items
        .filter(
          (item) => !item.error_code && ['for_sale', 'listed', 'sold'].includes(String(item.status ?? '')),
        )
        .map((item) => String(item.account_id)),
    ),
  ].filter((id) => requested.has(id));
  deps.removeAcknowledgedSelection(acknowledged, context);
  const added = Number(result.success_count || 0);
  const failed = Number(result.failed_count || 0);
  const detail = result.items.find((item) => item.status === 'failed');
  deps.notify(
    failed
      ? `已加入 ${added} 个，失败 ${failed} 个${detail?.message ? `：${String(detail.message)}` : ''}`
      : `已加入 ${added} 个账号，可在贩卖区查看`,
  );
  return deps.openSales?.();
}
