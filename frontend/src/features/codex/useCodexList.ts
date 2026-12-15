import { computed, nextTick, onScopeDispose, reactive, ref, watch } from 'vue';
import {
  codexApi,
  emptyCodexFilters,
  type CodexFilters,
  type CodexFacets,
  type CodexRow,
} from '../../api/codex';
import { isAbort } from '../../api/client';
import { clampPage, getPageCount } from '../../shared/pagination';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import { clearFilter } from './filterDefinitions';

/** 查询和 filename 选择归状态层，页面通过明确的方法提交操作。 */
export function useCodexList() {
  const filters = reactive<CodexFilters>(emptyCodexFilters());
  const items = ref<CodexRow[]>([]),
    facets = ref<CodexFacets>({});
  const total = ref(0),
    page = ref(1),
    size = ref(20),
    archived = ref(false);
  const selected = ref(new Set<string>()),
    loading = ref(false),
    error = ref(''),
    visible = ref(false);
  const gatedVisible = useVisibilityGate(() => visible.value);
  const request = useAbortableRequest();
  const pages = computed(() => getPageCount(total.value, size.value));
  const textFields = new Set<keyof CodexFilters>(['q', 'account_id', 'sub2api_id']);
  let scheduled = 0,
    disposed = false;
  let debounce: ReturnType<typeof setTimeout> | undefined;

  function invalidate() {
    ++scheduled;
    clearTimeout(debounce);
    debounce = undefined;
    request.cancel();
    loading.value = false;
  }
  function canRead() {
    return !disposed && gatedVisible.value;
  }
  function queueRefresh(delay = 0) {
    // Invalidate immediately: even a response arriving during text debounce is stale.
    invalidate();
    const ticket = scheduled;
    if (!canRead()) return;
    const run = () => {
      if (ticket === scheduled && canRead()) void refresh();
    };
    if (delay) debounce = setTimeout(run, delay);
    else void nextTick(run);
  }
  function keepSelectedFacets(incoming: CodexFacets): CodexFacets {
    const result = { ...incoming };
    for (const key of ['plan', 'status', 'oauth_status'] as const) {
      const entries = (incoming[key] || []).filter(
        (item) => item.value && (key !== 'status' || item.value !== 'archived'),
      );
      const value = filters[key];
      result[key] =
        value && !entries.some((item) => item.value === value) ? [...entries, { value, count: 0 }] : entries;
    }
    return result;
  }
  async function refresh(): Promise<void> {
    invalidate();
    if (!canRead()) return;
    const current = request.start();
    loading.value = true;
    try {
      // A single correction handles deletion of the last page without an unbounded loop.
      for (let correction = 0; correction < 2; correction++) {
        const query = {
          page: page.value,
          size: size.value,
          archived: archived.value,
          filters: { ...filters },
        };
        const result = await codexApi.list(query, current.signal);
        if (!current.isCurrent() || !canRead()) return;
        const count = Number(result.total);
        total.value = Number.isFinite(count) ? Math.max(0, Math.floor(count)) : 0;
        if (page.value > pages.value) {
          page.value = pages.value;
          if (!correction) continue;
          items.value = [];
          error.value = '列表范围已变化，请刷新后重试';
          return;
        }
        items.value = result.accounts || [];
        facets.value = keepSelectedFacets(result.facets || {});
        error.value = '';
        return;
      }
    } catch (cause) {
      if (current.isCurrent() && !isAbort(cause)) {
        error.value = cause instanceof Error ? cause.message : 'Codex 凭证加载失败';
      }
    } finally {
      if (current.isCurrent()) {
        current.finish();
        loading.value = false;
      }
    }
  }
  function setVisible(value: boolean) {
    if (disposed || value === visible.value) return;
    visible.value = value;
    if (!value) invalidate();
  }
  function setArchived(value: boolean) {
    if (disposed || value === archived.value) return;
    archived.value = value;
    selected.value = new Set();
    items.value = [];
    facets.value = {};
    total.value = 0;
    page.value = 1;
    error.value = '';
    queueRefresh();
  }
  function setPage(value: number) {
    if (disposed || !Number.isFinite(value)) return;
    const next = clampPage(Math.floor(value), total.value, size.value);
    if (next === page.value) return;
    page.value = next;
    queueRefresh();
  }
  function setSize(value: number) {
    if (disposed || !Number.isFinite(value) || value < 1) return;
    const next = Math.min(500, Math.floor(value));
    if (next === size.value) return;
    size.value = next;
    page.value = 1;
    queueRefresh();
  }
  function updateFilters(value: Partial<CodexFilters>) {
    if (disposed) return;
    const changed = (Object.keys(filters) as (keyof CodexFilters)[]).filter(
      (key) => value[key] !== undefined && value[key] !== filters[key],
    );
    if (!changed.length) return;
    for (const key of changed) filters[key] = value[key]!;
    page.value = 1;
    const onlyText = changed.every((key) => textFields.has(key));
    if (!onlyText) selected.value = new Set();
    queueRefresh(onlyText ? 250 : 0);
  }
  function resetFilters() {
    if (disposed) return;
    Object.assign(filters, emptyCodexFilters());
    selected.value = new Set();
    page.value = 1;
    queueRefresh();
  }
  function removeFilter(key: string) {
    updateFilters(clearFilter(filters, key));
  }
  function toggle(filename: string, checked: boolean) {
    const next = new Set(selected.value);
    if (checked) next.add(filename);
    else next.delete(filename);
    selected.value = next;
  }
  function togglePage(checked: boolean) {
    const next = new Set(selected.value);
    for (const item of items.value) {
      if (checked) next.add(item.filename);
      else next.delete(item.filename);
    }
    selected.value = next;
  }
  watch(
    gatedVisible,
    (active) => {
      if (disposed) return;
      if (active) queueRefresh();
      else invalidate();
    },
    { flush: 'sync' },
  );
  onScopeDispose(() => {
    disposed = true;
    invalidate();
  });
  return {
    filters,
    items,
    facets,
    total,
    page,
    size,
    pages,
    archived,
    selected,
    loading,
    error,
    visible,
    refresh,
    setVisible,
    setArchived,
    setPage,
    setSize,
    updateFilters,
    resetFilters,
    removeFilter,
    toggle,
    togglePage,
  };
}
