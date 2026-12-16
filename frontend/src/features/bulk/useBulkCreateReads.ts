import type { ComputedRef, Ref } from 'vue';
import { bulkQueryFacetsPath, bulkSelectionStatusPath } from '../../api/bulkCreateRead';
import {
  bulkId,
  type BulkCatalog,
  type BulkCreateDependencies,
  type BulkDraft,
  type BulkOperation,
  type BulkRecord,
} from './contracts';
import { aborted, record, type Facets, type Selection } from './bulkCreatePresentation';
import type { BulkCreateRuntime } from './useBulkCreateDraft';

export function useBulkCreateReads(options: {
  deps: BulkCreateDependencies;
  draft: Ref<BulkDraft>;
  selection: Ref<Selection | null>;
  catalog: Ref<BulkCatalog | null>;
  facets: Ref<Facets>;
  matched: Ref<number | null>;
  loading: Ref<boolean>;
  operations: ComputedRef<BulkOperation[]>;
  runtime: BulkCreateRuntime;
  saveDraft: () => void;
  saveSelection: () => void;
  report: (value: unknown, prefix?: string) => void;
}) {
  const { deps, draft, selection, catalog, facets, matched, loading, operations, runtime } = options;
  const facetCache = new Map<string, { facets: Facets; matched: number | null; at: number }>();
  const reads = new Set<AbortController>();
  let visible = true,
    initialized = false,
    initializePromise: Promise<void> | null = null,
    facetTimer: ReturnType<typeof setTimeout> | undefined;

  function clearFacetTimer() {
    clearTimeout(facetTimer);
  }

  function setVisible(value: boolean) {
    visible = value;
    if (!value) {
      clearTimeout(facetTimer);
      reads.forEach((controller) => controller.abort());
    }
  }

  async function read<T>(path: string): Promise<T> {
    const controller = new AbortController();
    reads.add(controller);
    try {
      const result = await deps.api.request<T>(path, { signal: controller.signal });
      if (controller.signal.aborted) throw new DOMException('读取已取消', 'AbortError');
      return result;
    } finally {
      reads.delete(controller);
    }
  }

  async function loadCatalog(force = false) {
    if (catalog.value && !force) return;
    const result = await read<BulkCatalog>('/catalog');
    if (runtime.disposed) return;
    catalog.value = result;
    if (!operations.value.some((item) => item.key === draft.value.operation_key)) {
      draft.value.operation_key = operations.value[0]?.key || '';
      selection.value = null;
      options.saveSelection();
      options.saveDraft();
    }
  }

  async function loadFacets() {
    if (!visible || runtime.disposed) return;
    const currentEpoch = runtime.epoch,
      signature = JSON.stringify(deps.adapter.normalize(draft.value.query));
    const cached = facetCache.get(signature);
    if (cached && deps.now() - cached.at < 30000) {
      facets.value = cached.facets;
      matched.value = cached.matched;
      return;
    }
    matched.value = null;
    const data = await read<BulkRecord>(bulkQueryFacetsPath(signature));
    const value = record(data.facets || data) as Facets,
      found = data.matched == null ? null : Number(data.matched);
    facetCache.set(signature, { facets: value, matched: found, at: deps.now() });
    if (facetCache.size > 10) facetCache.delete(facetCache.keys().next().value!);
    if (
      !runtime.disposed &&
      currentEpoch === runtime.epoch &&
      signature === JSON.stringify(deps.adapter.normalize(draft.value.query))
    ) {
      facets.value = value;
      matched.value = found;
    }
  }

  function scheduleFacets() {
    clearTimeout(facetTimer);
    if (!visible) return;
    const currentEpoch = runtime.epoch;
    facetTimer = setTimeout(() => {
      void loadFacets().catch((failure) => {
        if (!aborted(failure) && !runtime.disposed && currentEpoch === runtime.epoch)
          options.report(failure, '筛选选项更新失败：');
      });
    }, 350);
  }

  async function pollSelection() {
    if (!selection.value || !visible || runtime.disposed) return;
    const id = bulkId(selection.value.id),
      currentEpoch = runtime.epoch;
    const result = await read<Selection>(bulkSelectionStatusPath(id));
    if (runtime.disposed || currentEpoch !== runtime.epoch || selection.value?.id !== id) return;
    selection.value = { ...selection.value, ...result };
    options.saveSelection();
  }

  async function initialize() {
    if (!visible || runtime.disposed) return;
    if (initializePromise) return initializePromise;
    if (initialized) return;
    loading.value = true;
    initializePromise = (async () => {
      try {
        await loadCatalog();
        if (runtime.disposed || !visible) return;
        const currentEpoch = runtime.epoch;
        try {
          await loadFacets();
        } catch (failure) {
          if (aborted(failure)) return;
          if (currentEpoch === runtime.epoch) options.report(failure, '筛选选项读取失败：');
        }
        if (!runtime.disposed && currentEpoch === runtime.epoch && selection.value) await pollSelection();
        initialized = true;
      } catch (failure) {
        if (!aborted(failure) && !runtime.disposed) options.report(failure, '读取配置失败：');
      } finally {
        loading.value = false;
        initializePromise = null;
      }
    })();
    return initializePromise;
  }

  function dispose() {
    clearTimeout(facetTimer);
    reads.forEach((controller) => controller.abort());
    reads.clear();
  }

  return {
    isVisible: () => visible,
    isInitialized: () => initialized,
    setVisible,
    clearFacetTimer,
    loadCatalog,
    loadFacets,
    scheduleFacets,
    pollSelection,
    initialize,
    dispose,
  };
}
