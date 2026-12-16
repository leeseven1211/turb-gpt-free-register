import type { Ref } from 'vue';
import type { AccountPlanDetails, AccountStatusRow, AccountsReadApi } from '../../api/accounts';
import {
  copy,
  idOf,
  snapshot,
  type AccountPlanDetailsSnapshot,
  type AccountViewRow,
} from './accountListModel';

interface DetailEntry {
  revision: string;
  version: number;
  details?: AccountPlanDetails;
  request?: { version: number; controller: AbortController; promise: Promise<AccountPlanDetailsSnapshot> };
}
function aborted(): never {
  throw new DOMException('读取已失效', 'AbortError');
}
function fullDetails(row: AccountViewRow): AccountPlanDetails {
  return copy({
    account_promotions: row.account_promotions ?? null,
    promotion_query_snapshot: row.promotion_query_snapshot ?? null,
    plan_check_country_results: row.plan_check_country_results ?? [],
  });
}
export function useAccountPlanDetails(
  api: AccountsReadApi,
  items: Ref<AccountViewRow[]>,
  canRead: () => boolean,
) {
  const details = new Map<string, DetailEntry>();
  const consumers = new Map<number, string>();
  let consumerGeneration = 0;
  function hasDetailConsumers(accountId: string) {
    return [...consumers.values()].some((id) => id === accountId);
  }
  function pruneDetails() {
    const retained = new Set([...items.value.map((row) => String(row.id)), ...consumers.values()]);
    for (const [id, entry] of details)
      if (!retained.has(id)) {
        entry.request?.controller.abort();
        details.delete(id);
      }
  }
  function cancelDetails() {
    for (const entry of details.values()) {
      entry.request?.controller.abort();
      entry.request = undefined;
      ++entry.version;
    }
  }
  function acceptFullRow(row: AccountViewRow) {
    const id = String(row.id),
      old = details.get(id);
    // 完整列表提供公开详情，沿用空 revision，等待状态接口给出版本。
    old?.request?.controller.abort();
    details.set(id, { revision: '', version: (old?.version ?? 0) + 1, details: fullDetails(row) });
  }
  function hideConsumers() {
    cancelDetails();
    consumers.clear();
    pruneDetails();
  }
  function disposeDetails() {
    cancelDetails();
    consumers.clear();
    details.clear();
  }
  function applyStatus(row: AccountViewRow, incoming: AccountStatusRow, fields: string[]): AccountViewRow {
    const merged = copy(row) as unknown as Record<string, unknown>;
    for (const key of fields) delete merged[key];
    Object.assign(merged, copy(incoming));
    const id = String(row.id),
      old = details.get(id);
    if (!old || old.revision !== incoming.plan_details_revision) {
      // Old consumers join the latest version even when fetch ignores cancellation.
      old?.request?.controller.abort();
      details.set(id, { revision: incoming.plan_details_revision, version: (old?.version ?? 0) + 1 });
      const promotions = (value: typeof incoming.plan_summary.promotions) =>
        value?.map((item) => {
          const plan = item.plan;
          return { ...item, plan: typeof plan === 'string' && plan.trim() ? plan : 'plus' };
        }) ?? null;
      merged.account_promotions = promotions(incoming.plan_summary.promotions);
      merged.plan_check_country_results = incoming.plan_summary.countries.map((country) => {
        const { promotions: values, ...state } = country;
        return {
          ...state,
          ...(Array.isArray(values) ? { result: { account_promotions: promotions(values) } } : {}),
        };
      });
      delete merged.promotion_query_snapshot;
    }
    return merged as unknown as AccountViewRow;
  }
  async function ensureDetails(accountId: string): Promise<AccountPlanDetailsSnapshot> {
    if (!canRead() || !hasDetailConsumers(accountId)) aborted();
    const entry = details.get(accountId);
    if (!entry) aborted();
    if (entry.details) return snapshot({ accountId, revision: entry.revision, item: entry.details });
    if (entry.request) return entry.request.promise;
    const controller = new AbortController(),
      version = entry.version;
    const promise: Promise<AccountPlanDetailsSnapshot> = api
      .planDetails(accountId, controller.signal)
      .then(
        async (result) => {
          if (!canRead() || !hasDetailConsumers(accountId)) aborted();
          const latest = details.get(accountId);
          if (!latest) aborted();
          if (latest !== entry || latest.version !== version) return ensureDetails(accountId);
          latest.details = copy(result.item);
          items.value = items.value.map((row) =>
            String(row.id) === accountId ? { ...row, ...copy(result.item) } : row,
          );
          return snapshot({ accountId, revision: latest.revision, item: latest.details });
        },
        (cause) => {
          if (!canRead() || !hasDetailConsumers(accountId)) aborted();
          const latest = details.get(accountId);
          if (latest && (latest !== entry || latest.version !== version)) return ensureDetails(accountId);
          throw cause;
        },
      )
      .finally(() => {
        if (entry.request?.promise === promise) entry.request = undefined;
        pruneDetails();
      });
    entry.request = { version, controller, promise };
    return promise;
  }
  async function loadPlanDetails(
    accountId: string,
    openGeneration: number,
  ): Promise<AccountPlanDetailsSnapshot> {
    const id = idOf(accountId);
    for (;;) {
      if (consumers.get(openGeneration) !== id || !canRead()) aborted();
      const owner = details.get(id),
        version = owner?.version;
      let result: AccountPlanDetailsSnapshot;
      try {
        result = await ensureDetails(id);
      } catch (cause) {
        if (consumers.get(openGeneration) !== id || !canRead()) aborted();
        throw cause;
      }
      if (consumers.get(openGeneration) !== id || !canRead()) aborted();
      // Cover revision changes between the shared promise settling and this consumer resuming.
      if (details.get(id) !== owner || owner?.version !== version) continue;
      return result;
    }
  }
  function openPlanDetailsConsumer(accountId: string) {
    const id = idOf(accountId),
      openGeneration = ++consumerGeneration;
    if (!details.has(id)) throw new Error('账号详情已失效，请刷新列表');
    consumers.set(openGeneration, id);
    return {
      openGeneration,
      loadPlanDetails,
      release() {
        if (!consumers.delete(openGeneration)) return;
        // Keep page caches, but only an open consumer may keep a request alive.
        // Releasing one lease must not cancel another consumer's shared read.
        if (!hasDetailConsumers(id)) {
          const entry = details.get(id);
          if (entry?.request) {
            entry.request.controller.abort();
            entry.request = undefined;
            ++entry.version;
          }
        }
        pruneDetails();
      },
    };
  }
  return {
    pruneDetails,
    cancelDetails,
    acceptFullRow,
    applyStatus,
    hideConsumers,
    disposeDetails,
    openPlanDetailsConsumer,
    loadPlanDetails,
  };
}
