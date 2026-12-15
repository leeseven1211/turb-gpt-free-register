import { computed, onScopeDispose, ref, shallowRef } from 'vue';
import type { SalesApi, SalesItem, SalesStatus, SalesReceipt } from '../../api/sales';
import { readSalesListPage } from '../../api/salesListRead';

export function useSalesList(
  api: SalesApi,
  notify: (message: string) => void = () => {},
  onBatchResult: (items: SalesReceipt[]) => void = () => {},
) {
  const items = shallowRef<SalesItem[]>([]),
    total = ref(0),
    page = ref(1),
    pageSize = ref(20);
  const status = ref(''),
    shopId = ref<number | null>(null),
    sourceId = ref(''),
    query = ref(''),
    queryDraft = ref('');
  const counts = ref({ all: 0, for_sale: 0, listed: 0, sold: 0 });
  const selected = ref<Set<number>>(new Set()),
    loading = ref(false),
    error = ref(''),
    visible = ref(false);
  const pages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)));
  let generation = 0;
  let scheduledRead = 0;
  function clearSelection() {
    selected.value = new Set();
  }

  // 提交时立即使旧响应失效；同轮分页事件只读取最后一组参数。
  function scheduleRefresh() {
    const ticket = ++scheduledRead;
    generation++;
    loading.value = visible.value;
    error.value = '';
    return Promise.resolve().then(() => {
      if (ticket !== scheduledRead || !visible.value) return;
      return refresh();
    });
  }
  function setQuery(value: string) {
    queryDraft.value = value;
  }
  function search() {
    if (query.value !== queryDraft.value) clearSelection();
    query.value = queryDraft.value;
    page.value = 1;
    return scheduleRefresh();
  }
  function applyFilters() {
    page.value = 1;
    clearSelection();
    return scheduleRefresh();
  }
  function setSource(value: string) {
    if (sourceId.value === value) return;
    sourceId.value = value;
    return applyFilters();
  }
  function setShop(value: number | null) {
    if (shopId.value === value) return;
    shopId.value = value;
    return applyFilters();
  }
  function clearShopFilter(id: number) {
    if (shopId.value !== id) return;
    shopId.value = null;
    page.value = 1;
    clearSelection();
    generation++;
    scheduledRead++;
    loading.value = false;
  }
  async function refresh() {
    scheduledRead++;
    await readList(true);
  }
  async function readList(allowCorrection: boolean) {
    if (!visible.value) return;
    const current = ++generation;
    loading.value = true;
    error.value = '';
    try {
      const result = await readSalesListPage(api, {
        page: page.value,
        pageSize: pageSize.value,
        filters: {
          status: status.value,
          shopId: shopId.value,
          sourceId: sourceId.value,
          q: query.value,
        },
      });
      if (current !== generation) return;
      total.value = result.total;
      counts.value = result.counts;
      if (page.value > pages.value) {
        page.value = pages.value;
        if (allowCorrection) await readList(false);
        else {
          items.value = [];
          error.value = '列表数据持续变化，页码已调整，请刷新后重试。';
        }
        return;
      }
      items.value = result.items;
    } catch (cause) {
      if (current !== generation) return;
      error.value = cause instanceof Error ? cause.message : '销售列表加载失败，请稍后重试。';
    } finally {
      if (current === generation) loading.value = false;
    }
  }
  function setStatus(value: string) {
    if (status.value === value) return;
    status.value = value;
    return applyFilters();
  }
  function toggle(id: number, value?: boolean) {
    const next = new Set(selected.value);
    if (value === undefined ? next.has(id) : !value) next.delete(id);
    else next.add(id);
    selected.value = next;
  }
  function togglePage(value: boolean) {
    const next = new Set(selected.value);
    items.value.forEach((item) => (value ? next.add(item.id) : next.delete(item.id)));
    selected.value = next;
  }
  async function changeStatus(next: SalesStatus) {
    const ids = [...selected.value];
    if (!ids.length) {
      notify('请先选择销售条目');
      return;
    }
    try {
      const result = await api.changeStatus({ item_ids: ids, status: next });
      const failed = new Set(
        result.items.filter((item) => item.status === 'failed' || item.error_code).map((item) => item.id),
      );
      selected.value = new Set(ids.filter((id) => failed.has(id)));
      onBatchResult(result.items);
      if (result.failed_count) notify(`已完成 ${result.success_count} 项，失败 ${result.failed_count} 项`);
      else notify(`已更新 ${result.success_count} 项`);
      await refresh();
    } catch (cause) {
      notify(cause instanceof Error ? cause.message : '批量修改状态失败，请稍后重试。');
    }
  }
  async function releaseItems(ids: number[]) {
    const result = await api.releaseItems({ item_ids: ids });
    const next = new Set(selected.value);
    for (const item of result.items) {
      if (item.status === 'released' && !item.error_code) next.delete(item.id);
      else next.add(item.id);
    }
    selected.value = next;
    onBatchResult(result.items);
    const summary = `已移出贩卖区 ${result.released_count} 项`;
    notify(result.failed_count ? `${summary}，失败 ${result.failed_count} 项` : summary);
    await refresh();
  }
  function setPage(value: number) {
    const next = Math.min(pages.value, Math.max(1, value));
    if (next === page.value) return;
    page.value = next;
    void scheduleRefresh();
  }
  function setSize(value: number) {
    if (value === pageSize.value) return;
    pageSize.value = value;
    page.value = 1;
    void scheduleRefresh();
  }
  function setVisible(value: boolean) {
    if (visible.value === value) return;
    visible.value = value;
    if (!value) {
      generation++;
      scheduledRead++;
      loading.value = false;
      return;
    }
    void refresh();
  }
  onScopeDispose(() => setVisible(false));
  return {
    items,
    total,
    page,
    pageSize,
    status,
    shopId,
    sourceId,
    query,
    queryDraft,
    counts,
    pages,
    selected,
    loading,
    error,
    visible,
    refresh,
    setVisible,
    setStatus,
    toggle,
    togglePage,
    clearSelection,
    changeStatus,
    releaseItems,
    setPage,
    setSize,
    setQuery,
    setSource,
    setShop,
    search,
    applyFilters,
    clearShopFilter,
  };
}
