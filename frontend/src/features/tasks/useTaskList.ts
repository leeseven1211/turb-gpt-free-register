import {computed, nextTick, onScopeDispose, reactive, ref, watch} from 'vue';
import {emptyFilters, tasksApi, type Facets, type OperationList, type OperationTask, type TaskFilters, type TaskId} from '../../api/tasks';
import {isAbort} from '../../api/client';

/** 列表拥有自己的请求、筛选、选择和轮询；页面外部只能通过显式方法访问。 */
export function useTaskList() {
  const filters = reactive<TaskFilters>(emptyFilters());
  const page = ref(1), size = ref(20), total = ref(0);
  const items = ref<OperationTask[]>([]), facets = ref<Facets>({});
  const diagnosticCoverage = ref<OperationList['diagnostic_coverage']>();
  const selected = ref(new Set<TaskId>()), loading = ref(false), error = ref('');
  const visible = ref(false);
  const pages = computed(() => Math.max(1, Math.ceil(total.value / size.value)));
  let requestId = 0, controller: AbortController | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined, debounce: ReturnType<typeof setTimeout> | undefined;
  let queuedRefresh = 0;
  let metadataAt = 0, metadataFilters = '', revision = '', renderedSignature = '';
  let facetsVisible = false;
  const textFilters = new Set<keyof TaskFilters>(['task_id', 'target', 'batch', 'result']);
  let normalizedDelay: number | undefined;
  const filterSignature = () => JSON.stringify({...filters});
  const facetsNeedRefresh = (signature = filterSignature()) =>
    facetsVisible && (metadataFilters !== signature || Date.now() - metadataAt >= 30000);

  function queueRefresh(delay = 0, background = false) {
    clearTimeout(debounce);
    const version = ++queuedRefresh;
    const load = () => {
      if (version === queuedRefresh && visible.value && !document.hidden) void refresh({background});
    };
    if (delay) debounce = setTimeout(load, delay);
    else void nextTick(load);
  }
  const schedule = () => {
    clearTimeout(timer);
    if (visible.value && !document.hidden) timer = setTimeout(() => void refresh({background: true}), 5000);
  };
  async function refresh(options: {metadata?: boolean; background?: boolean} = {}) {
    clearTimeout(timer);
    clearTimeout(debounce);
    ++queuedRefresh;
    const query = {...filters, page: page.value, page_size: size.value};
    const signature = JSON.stringify(query);
    const activeFilters = filterSignature();
    const metadata = Boolean(options.metadata || facetsNeedRefresh(activeFilters));
    const id = ++requestId;
    controller?.abort();
    controller = new AbortController();
    // 后台同步沿用当前范围的内容和空状态，主动读取仍保留加载反馈。
    loading.value = !options.background || renderedSignature !== signature;
    try {
      const result = await tasksApi.list({...query, include_facets: metadata ? 1 : 0, include_diagnostic_facets: metadata ? 1 : 0, include_batches: 0}, controller.signal);
      if (id !== requestId) return;
      total.value = Number(result.total || 0);
      if (page.value > pages.value) { page.value = pages.value; return; }
      const nextRevision = signature + (result.revision || JSON.stringify(result.items));
      if (revision !== nextRevision) {
        items.value = result.items || [];
        revision = nextRevision;
        const ids = new Set(items.value.map(item => item.id));
        selected.value = new Set([...selected.value].filter(value => ids.has(value)));
      }
      if (result.facets) facets.value = result.facets;
      if (result.diagnostic_coverage) diagnosticCoverage.value = result.diagnostic_coverage;
      if (metadata) { metadataAt = Date.now(); metadataFilters = activeFilters; }
      renderedSignature = signature;
      error.value = '';
    } catch (cause) {
      if (id === requestId && !isAbort(cause)) error.value = cause instanceof Error ? cause.message : '任务列表加载失败';
    } finally {
      if (id === requestId) {
        loading.value = false;
        controller = null;
        if (!metadata && facetsNeedRefresh()) queueRefresh(0, true);
        else schedule();
      }
    }
  }
  function setVisible(value: boolean) {
    if (value === visible.value) return;
    visible.value = value;
    clearTimeout(timer);
    clearTimeout(debounce);
    if (value && !document.hidden) queueRefresh(0, true);
    else { ++queuedRefresh; controller?.abort(); ++requestId; loading.value = false; }
  }
  function setFacetsVisible(value: boolean) {
    if (value === facetsVisible) return;
    facetsVisible = value;
    if (!controller && facetsNeedRefresh() && visible.value && !document.hidden) queueRefresh(0, true);
  }
  function applyFilters(value: Partial<TaskFilters>, replace = true) {
    Object.assign(filters, replace ? {...emptyFilters(), ...value} : value);
    page.value = 1;
    selected.value = new Set();
  }
  function toggle(id: TaskId, checked: boolean) {
    const next = new Set(selected.value);
    checked ? next.add(id) : next.delete(id);
    selected.value = next;
  }
  function togglePage(checked: boolean) { selected.value = new Set(checked ? items.value.map(item => item.id) : []); }
  watch(() => ({...filters, page: page.value, page_size: size.value}), (query, previous) => {
    selected.value = new Set();
    clearTimeout(timer);
    const changed = (Object.keys(filters) as (keyof TaskFilters)[]).filter(key => query[key] !== previous[key]);
    if (changed.length) {
      facets.value = {};
      diagnosticCoverage.value = undefined;
      metadataFilters = '';
      normalizedDelay = changed.every(key => textFilters.has(key)) && query.page_size === previous.page_size ? 260 : 0;
      // 页码归一后由同一观察入口发起请求，保留文本防抖，避免第二个 page watcher 重复读取。
      if (page.value !== 1) { page.value = 1; return; }
    }
    const delay = normalizedDelay ?? 0;
    normalizedDelay = undefined;
    ++requestId;
    controller?.abort();
    queueRefresh(delay);
  });
  const visibilityChanged = () => {
    clearTimeout(timer);
    if (document.hidden) { ++queuedRefresh; clearTimeout(debounce); controller?.abort(); ++requestId; loading.value = false; }
    else if (visible.value) queueRefresh(0, true);
  };
  document.addEventListener('visibilitychange', visibilityChanged);
  onScopeDispose(() => {
    ++requestId; ++queuedRefresh; controller?.abort(); clearTimeout(timer); clearTimeout(debounce);
    document.removeEventListener('visibilitychange', visibilityChanged);
  });
  return {filters, page, size, pages, total, items, facets, diagnosticCoverage, selected, loading, error, visible,
    refresh, setVisible, setFacetsVisible, applyFilters, toggle, togglePage};
}
