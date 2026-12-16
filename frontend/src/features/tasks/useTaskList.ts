import { computed, nextTick, onScopeDispose, reactive, ref, watch } from 'vue';
import {
  emptyFilters,
  tasksApi,
  type Facets,
  type OperationTask,
  type TaskFilters,
  type TaskId,
} from '../../api/tasks';
import { isAbort } from '../../api/client';
import { readTaskListPage, type TaskListReadQuery } from '../../api/taskListRead';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import {
  clearColumnFilter,
  filterColumns,
  filterSummary,
  isFilterActive,
  selectedTaskTypes,
} from './filterDefinitions';

/** 列表拥有自己的请求、筛选、选择和轮询；页面外部只能通过显式方法访问。 */
export function useTaskList() {
  const filters = reactive<TaskFilters>(emptyFilters());
  const page = ref(1),
    size = ref(20),
    total = ref(0);
  const items = ref<OperationTask[]>([]),
    facets = ref<Facets>({});
  const selected = ref(new Set<TaskId>()),
    loading = ref(false),
    error = ref('');
  const visible = ref(false);
  const gatedVisible = useVisibilityGate(() => visible.value);
  const targetDraft = ref(filters.target || '');
  let targetTimer: ReturnType<typeof setTimeout> | undefined;
  let targetCommit: { value: string } | undefined;
  const pages = computed(() => Math.max(1, Math.ceil(total.value / size.value)));
  const activeFilters = computed(() => filterColumns.filter((column) => isFilterActive(column, filters)));
  const hasTeamFilter = computed(() => Boolean(filters.team_id));
  const filterChips = computed(() => {
    const chips = activeFilters.value.map((column) => {
      const title = `${column.label}：${filterSummary(column, filters, facets.value)}`;
      const count = column.key === 'type' ? selectedTaskTypes(filters.type).length : 0;
      return {
        key: column.key as string,
        label: count > 2 ? `类型：已选 ${count} 种` : title,
        title,
        removeLabel: `清除${column.label}筛选`,
      };
    });
    if (filters.team_id) {
      const label = `Team：#${filters.team_id}`;
      chips.push({ key: 'team_id', label, title: label, removeLabel: '清除 Team 筛选' });
    }
    return chips;
  });
  const request = useAbortableRequest();
  let timer: ReturnType<typeof setTimeout> | undefined, debounce: ReturnType<typeof setTimeout> | undefined;
  let queuedRefresh = 0;
  let metadataAt = 0,
    metadataFilters = '',
    revision = '',
    renderedSignature = '';
  let facetsVisible = false;
  const textFilters = new Set<keyof TaskFilters>(['task_id', 'target', 'batch', 'result']);
  let normalizedDelay: number | undefined;
  const snapshotQuery = (): TaskListReadQuery => ({
    filters: { ...filters },
    page: page.value,
    pageSize: size.value,
  });
  const filterSignature = () => JSON.stringify({ ...filters });
  const facetsNeedRefresh = (signature = filterSignature()) =>
    facetsVisible && (metadataFilters !== signature || Date.now() - metadataAt >= 30000);

  function queueRefresh(delay = 0, background = false) {
    clearTimeout(debounce);
    const version = ++queuedRefresh;
    const load = () => {
      if (version === queuedRefresh && gatedVisible.value) void refresh({ background });
    };
    if (delay) debounce = setTimeout(load, delay);
    else void nextTick(load);
  }
  const schedule = () => {
    clearTimeout(timer);
    if (gatedVisible.value) timer = setTimeout(() => void refresh({ background: true }), 5000);
  };
  async function refresh(options: { metadata?: boolean; background?: boolean } = {}) {
    clearTimeout(timer);
    clearTimeout(debounce);
    ++queuedRefresh;
    const query = snapshotQuery();
    const signature = JSON.stringify(query);
    const active = filterSignature();
    const metadata = Boolean(options.metadata || facetsNeedRefresh(active));
    const current = request.start();
    // 后台同步沿用当前范围的内容和空状态，主动读取仍保留加载反馈。
    loading.value = !options.background || renderedSignature !== signature;
    try {
      const result = await readTaskListPage(tasksApi, query, metadata, current.signal);
      if (!current.isCurrent()) return;
      total.value = Number(result.total || 0);
      if (page.value > pages.value) {
        page.value = pages.value;
        return;
      }
      const nextRevision = signature + (result.revision || JSON.stringify(result.items));
      if (revision !== nextRevision) {
        items.value = result.items || [];
        revision = nextRevision;
        const ids = new Set(items.value.map((item) => item.id));
        selected.value = new Set([...selected.value].filter((value) => ids.has(value)));
      }
      if (result.facets) facets.value = result.facets;
      if (metadata) {
        metadataAt = Date.now();
        metadataFilters = active;
      }
      renderedSignature = signature;
      error.value = '';
    } catch (cause) {
      if (current.isCurrent() && !isAbort(cause))
        error.value = cause instanceof Error ? cause.message : '任务列表加载失败';
    } finally {
      if (current.isCurrent()) {
        current.finish();
        loading.value = false;
        if (!metadata && facetsNeedRefresh()) queueRefresh(0, true);
        else schedule();
      }
    }
  }
  function setVisible(value: boolean) {
    if (value === visible.value) return;
    visible.value = value;
  }
  function setFacetsVisible(value: boolean) {
    if (value === facetsVisible) return;
    facetsVisible = value;
    if (!request.active() && facetsNeedRefresh() && gatedVisible.value) queueRefresh(0, true);
  }
  function applyFilters(value: Partial<TaskFilters>, replace = true) {
    Object.assign(filters, replace ? { ...emptyFilters(), ...value } : value);
    page.value = 1;
    selected.value = new Set();
  }
  function updateFilters(value: TaskFilters) {
    Object.assign(filters, value);
  }
  function commitTarget(rawValue: string) {
    clearTimeout(targetTimer);
    const next = rawValue.trim();
    if (next === (filters.target || '')) return;
    const submission = { value: next };
    targetCommit = submission;
    // 顶部输入已完成等待；立即取消旧读取，由查询观察入口统一归页和提交。
    clearTimeout(timer);
    clearTimeout(debounce);
    ++queuedRefresh;
    request.cancel();
    updateFilters({ ...filters, target: next });
    void nextTick(() => {
      if (targetCommit === submission) targetCommit = undefined;
    });
  }
  function onTargetInput(value: string) {
    targetDraft.value = value;
    clearTimeout(targetTimer);
    targetTimer = setTimeout(() => commitTarget(value), 250);
  }
  function clearTargetSearch() {
    clearTimeout(targetTimer);
    targetDraft.value = '';
    commitTarget('');
  }
  function removeFilter(key: string) {
    if (key === 'team_id') {
      updateFilters({ ...filters, team_id: '' });
      return;
    }
    const column = filterColumns.find((column) => column.key === key);
    if (column) updateFilters(clearColumnFilter(column, filters));
  }
  function setPage(value: number) {
    page.value = value;
  }
  function setSize(value: number) {
    size.value = value;
  }
  function toggle(id: TaskId, checked: boolean) {
    const next = new Set(selected.value);
    if (checked) next.add(id);
    else next.delete(id);
    selected.value = next;
  }
  function togglePage(checked: boolean) {
    selected.value = new Set(checked ? items.value.map((item) => item.id) : []);
  }
  watch(snapshotQuery, (query, previous) => {
    selected.value = new Set();
    clearTimeout(timer);
    const changed = (Object.keys(filters) as (keyof TaskFilters)[]).filter(
      (key) => query.filters[key] !== previous.filters[key],
    );
    const targetReady = changed.includes('target') && targetCommit?.value === query.filters.target;
    targetCommit = undefined;
    if (changed.length) {
      facets.value = {};
      metadataFilters = '';
      normalizedDelay =
        !targetReady && changed.every((key) => textFilters.has(key)) && query.pageSize === previous.pageSize
          ? 260
          : 0;
      // 页码归一后由同一观察入口发起请求，保留文本防抖，避免第二个 page watcher 重复读取。
      if (page.value !== 1) {
        page.value = 1;
        return;
      }
    }
    const delay = normalizedDelay ?? 0;
    normalizedDelay = undefined;
    request.cancel();
    queueRefresh(delay);
  });
  watch(
    () => filters.target,
    (value) => {
      clearTimeout(targetTimer);
      targetDraft.value = value || '';
    },
  );
  watch(
    gatedVisible,
    (active) => {
      clearTimeout(timer);
      clearTimeout(debounce);
      if (active) {
        queueRefresh(0, true);
      } else {
        ++queuedRefresh;
        request.cancel();
        loading.value = false;
      }
    },
    { flush: 'sync' },
  );
  onScopeDispose(() => {
    ++queuedRefresh;
    request.cancel();
    clearTimeout(timer);
    clearTimeout(debounce);
    clearTimeout(targetTimer);
  });
  return {
    filters,
    page,
    size,
    pages,
    total,
    items,
    facets,
    selected,
    loading,
    error,
    visible,
    targetDraft,
    activeFilters,
    hasTeamFilter,
    filterChips,
    refresh,
    setVisible,
    setFacetsVisible,
    applyFilters,
    updateFilters,
    removeFilter,
    setPage,
    setSize,
    onTargetInput,
    commitTarget,
    clearTargetSearch,
    toggle,
    togglePage,
  };
}
