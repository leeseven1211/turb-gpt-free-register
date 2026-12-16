import { computed, onScopeDispose, readonly, ref, shallowRef, watch } from 'vue';
import { readBulkPage, requestBulkList } from '../../api/bulkList';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import type { BulkListDependencies, BulkNavigation } from './contracts';

const filterKeys = ['q', 'operation', 'state', 'created_from', 'created_to'] as const;
export type BulkListFilter = (typeof filterKeys)[number];
type Filters = Partial<Record<BulkListFilter, string>>;

function listNavigation(source: BulkNavigation): BulkNavigation {
  const result: BulkNavigation = { tab: 'bulk', view: 'list', cursor: source.cursor || '' };
  for (const key of filterKeys) result[key] = source[key] || '';
  return result;
}

/** The shell starts refreshes and owns the polling timer. */
export function useBulkList(source: () => BulkNavigation, deps: BulkListDependencies) {
  const navigation = shallowRef(listNavigation(source()));
  const page = shallowRef<ReturnType<typeof readBulkPage> | null>(null);
  const previousCursors = shallowRef<string[]>([]);
  const hasPrevious = computed(() => previousCursors.value.length > 0);
  const visible = ref(false);
  const loading = ref(false);
  const error = ref('');
  let disposed = false;
  const request = useAbortableRequest();
  let pending: Promise<void> | undefined;

  function cancel() {
    request.cancel();
    pending = undefined;
    loading.value = false;
  }

  function changeRange(next: BulkNavigation) {
    if (
      next.cursor === navigation.value.cursor &&
      filterKeys.every((key) => next[key] === navigation.value[key])
    )
      return false;
    cancel();
    navigation.value = next;
    page.value = null;
    error.value = '';
    return true;
  }

  function refresh(poll = false, canRender?: () => boolean): Promise<void> {
    if (disposed || !visible.value || source().view !== 'list') return Promise.resolve();
    if (pending) {
      if (!poll) loading.value = true;
      return pending;
    }
    const handle = request.start();
    loading.value = !poll || !page.value;
    const read = async () => {
      try {
        const response = await requestBulkList(deps.api, navigation.value, handle.signal);
        if (!handle.isCurrent() || handle.signal.aborted || (canRender && !canRender())) return;
        const previous = page.value;
        const next = readBulkPage(response);
        page.value = next;
        error.value = '';
        if (
          poll &&
          previous &&
          (previous.items.length !== next.items.length ||
            previous.items.some((row, i) => row.id !== next.items[i]?.id))
        ) {
          deps.callbacks.notify?.('批次列表已更新');
        }
      } catch (cause) {
        if (
          !handle.isCurrent() ||
          handle.signal.aborted ||
          (cause instanceof Error && cause.name === 'AbortError')
        )
          return;
        error.value = cause instanceof Error ? cause.message : '读取批次失败，请重试';
        if (
          cause instanceof Error &&
          'status' in cause &&
          cause.status === 401 &&
          !error.value.includes('登录')
        )
          error.value += '，请重新登录后返回';
      }
    };
    // Keep cleanup asynchronous even if query construction or the adapter throws synchronously.
    pending = read().finally(() => {
      if (!handle.isCurrent()) return;
      handle.finish();
      pending = undefined;
      loading.value = false;
    });
    return pending;
  }

  function transition(extra: Partial<BulkNavigation>) {
    changeRange(listNavigation({ ...navigation.value, ...extra }));
    deps.callbacks.updateNavigation(extra);
    return refresh();
  }

  function applyFilters(filters: Filters) {
    previousCursors.value = [];
    return transition({ ...filters, cursor: '' });
  }

  function removeFilter(key: string) {
    if (key === 'date') return applyFilters({ created_from: '', created_to: '' });
    return applyFilters({ [key as BulkListFilter]: '' });
  }

  function next() {
    if (!visible.value || loading.value || !page.value?.nextCursor) return;
    const cursor = page.value.nextCursor;
    previousCursors.value = [...previousCursors.value, navigation.value.cursor || ''];
    return transition({ cursor });
  }

  function previous() {
    const stack = previousCursors.value;
    if (!visible.value || loading.value || !stack.length) return;
    previousCursors.value = stack.slice(0, -1);
    return transition({ cursor: stack[stack.length - 1]! });
  }

  function first() {
    if (!visible.value || loading.value || !navigation.value.cursor) return;
    previousCursors.value = [];
    return transition({ cursor: '' });
  }

  function setVisible(value: boolean) {
    visible.value = value;
    if (!value) cancel();
  }

  watch(
    source,
    (nav) => {
      if (nav.view !== 'list') {
        cancel();
        return;
      }
      if (!changeRange(listNavigation(nav))) return;
      previousCursors.value = [];
      if (visible.value) void refresh();
    },
    { deep: true },
  );

  onScopeDispose(() => {
    disposed = true;
    cancel();
  });
  return {
    navigation: readonly(navigation),
    items: computed(() => page.value?.items ?? []),
    summary: computed(() => page.value?.summary ?? {}),
    nextCursor: computed(() => page.value?.nextCursor ?? null),
    loading: readonly(loading),
    visible: readonly(visible),
    error: readonly(error),
    hasPrevious,
    stale: computed(() => !page.value),
    refresh,
    setVisible,
    applyFilters,
    removeFilter,
    next,
    previous,
    first,
    resetFilters: () => applyFilters({ q: '', operation: '', state: '', created_from: '', created_to: '' }),
  };
}
