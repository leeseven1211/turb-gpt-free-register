import { computed, onScopeDispose, ref } from 'vue';
import type { BulkApiError } from '../../api/bulk';
import { accountFilters } from '../accounts/filterDefinitions';
import type { BulkCatalog, BulkCreateDependencies, BulkDraft } from './contracts';
import {
  defaultBulkDraft,
  draftKey,
  formatBulkCreateFailure,
  selectionKey,
  type Facets,
  type Selection,
} from './bulkCreatePresentation';
import { useBulkCreateDraft, type BulkCreateRuntime } from './useBulkCreateDraft';
import { useBulkCreateReads } from './useBulkCreateReads';
import { useBulkCreateRecovery } from './useBulkCreateRecovery';
import { useBulkCreateSubmit } from './useBulkCreateSubmit';

/** Owns the create form. The containing page alone schedules selection polling. */
export function useBulkCreate(deps: BulkCreateDependencies) {
  const readSaved = (key: string): unknown => {
    try {
      return JSON.parse(deps.storage.getItem(key) || 'null');
    } catch {
      return null;
    }
  };
  const draft = ref<BulkDraft>(defaultBulkDraft(deps.adapter)),
    selection = ref<Selection | null>(null),
    catalog = ref<BulkCatalog | null>(null);
  const facets = ref<Facets>({}),
    matched = ref<number | null>(null),
    loading = ref(false),
    creating = ref(false),
    recovering = ref(false);
  const error = ref(''),
    errorField = ref(''),
    existingBatchId = ref(''),
    pendingRevision = ref(0);
  const runtime: BulkCreateRuntime = { epoch: 0, disposed: false, pendingCreation: null };

  const operations = computed(() => catalog.value?.operations || []);
  const operation = computed(() => operations.value.find((item) => item.key === draft.value.operation_key));
  const configRevision = computed(() =>
    String(
      operation.value?.effective_settings?.config_revision ??
        operation.value?.config_revision ??
        catalog.value?.config_revision ??
        '',
    ),
  );
  const selectionState = computed(() => selection.value?.state || selection.value?.status || '');
  const needsRefresh = computed(() => selectionState.value === 'preparing');
  const concurrencyMax = computed(() => Number(catalog.value?.limits?.concurrency_max) || 128);
  const pendingReceipts = computed(() => {
    void pendingRevision.value;
    try {
      return deps.intents.pending();
    } catch {
      return null;
    }
  });
  const pendingCount = computed(() => pendingReceipts.value?.length ?? 1);

  function clearError() {
    error.value = '';
    errorField.value = '';
    existingBatchId.value = '';
  }

  function report(value: unknown, prefix = '') {
    const failure = value as Partial<BulkApiError>;
    const text = formatBulkCreateFailure(value, prefix);
    if (failure.field) {
      error.value = text;
      errorField.value = failure.field;
      return;
    }
    error.value = '';
    errorField.value = '';
    deps.callbacks.notify(text);
  }

  const draftRef: { current?: ReturnType<typeof useBulkCreateDraft> } = {};
  const readsApi = useBulkCreateReads({
    deps,
    draft,
    selection,
    catalog,
    facets,
    matched,
    loading,
    operations,
    runtime,
    saveDraft: () => draftRef.current?.saveDraft(),
    saveSelection: () => draftRef.current?.saveSelection(),
    report,
  });

  const draftApi = useBulkCreateDraft({
    deps,
    draft,
    selection,
    catalog,
    facets,
    matched,
    creating,
    operation,
    selectionState,
    runtime,
    clearError,
    clearFacetTimer: readsApi.clearFacetTimer,
    scheduleFacets: readsApi.scheduleFacets,
    isInitialized: readsApi.isInitialized,
  });
  draftRef.current = draftApi;

  draftApi.restoreDraft(readSaved(draftKey), readSaved(selectionKey));

  const submitApi = useBulkCreateSubmit({
    deps,
    draft,
    selection,
    creating,
    recovering,
    error,
    errorField,
    existingBatchId,
    pendingRevision,
    operation,
    configRevision,
    selectionState,
    concurrencyMax,
    runtime,
    clearError,
    report,
    saveDraft: draftApi.saveDraft,
    saveSelection: draftApi.saveSelection,
    parameters: draftApi.parameters,
    isVisible: readsApi.isVisible,
    isInitialized: readsApi.isInitialized,
    initialize: readsApi.initialize,
    loadCatalog: readsApi.loadCatalog,
    loadFacets: readsApi.loadFacets,
    pollSelection: readsApi.pollSelection,
  });

  const recoveryApi = useBulkCreateRecovery({
    deps,
    selection,
    creating,
    recovering,
    pendingRevision,
    runtime,
    clearError,
    report,
    saveSelection: draftApi.saveSelection,
    restoreDraft: draftApi.restoreDraft,
    invalidate: draftApi.invalidate,
    isVisible: readsApi.isVisible,
  });

  onScopeDispose(() => {
    runtime.disposed = true;
    runtime.epoch++;
    readsApi.dispose();
    runtime.pendingCreation = null;
  });

  return {
    draft,
    selection,
    catalog,
    facets,
    matched,
    loading,
    creating,
    recovering,
    error,
    errorField,
    existingBatchId,
    operations,
    operation,
    configRevision,
    selectionState,
    needsRefresh,
    concurrencyMax,
    pendingCount,
    pendingReceipts,
    count: draftApi.count,
    scopeLabel: draftApi.scopeLabel,
    summary: draftApi.summary,
    hint: draftApi.hint,
    availabilityWarning: draftApi.availabilityWarning,
    chips: draftApi.chips,
    accountFilters,
    filterOptionGroups: draftApi.filterOptionGroups,
    initialize: readsApi.initialize,
    refresh: submitApi.refresh,
    recover: recoveryApi.recover,
    restoreSelectionRequest: recoveryApi.restoreSelectionRequest,
    loadFacets: readsApi.loadFacets,
    applySeed: draftApi.applySeed,
    setVisible: readsApi.setVisible,
    setDraftField: draftApi.setDraftField,
    setOperation: draftApi.setOperation,
    setQueryField: draftApi.setQueryField,
    clearFilter: draftApi.clearFilter,
    clearFilters: draftApi.clearFilters,
    filterOptions: draftApi.filterOptions,
    createBatch: submitApi.createBatch,
    clearError,
  };
}
