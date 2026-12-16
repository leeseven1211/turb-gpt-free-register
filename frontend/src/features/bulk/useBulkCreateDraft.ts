import { computed, type ComputedRef, type Ref } from 'vue';
import type { AccountQuerySpec } from '../accounts/queryAdapter';
import type { AccountFilterField, AccountFilterKey } from '../accounts/filterDefinitions';
import type { BulkCatalog, BulkCreateDependencies, BulkDraft, BulkOperation, BulkRecord } from './contracts';
import {
  clone,
  computeAvailabilityWarning,
  computeCreateHint,
  computeCreateSummary,
  computeFilterOptionGroups,
  computeQueryChips,
  computeScopeLabel,
  hasSelectionOverrides,
  normalizedBulkDraft,
  record,
  scopeReviewHint,
  selectionKey,
  draftKey,
  type FacetOption,
  type Facets,
  type Selection,
} from './bulkCreatePresentation';

export interface BulkCreateRuntime {
  epoch: number;
  disposed: boolean;
  pendingCreation: { epoch: number; paused: boolean } | null;
}

export function useBulkCreateDraft(options: {
  deps: BulkCreateDependencies;
  draft: Ref<BulkDraft>;
  selection: Ref<Selection | null>;
  catalog: Ref<BulkCatalog | null>;
  facets: Ref<Facets>;
  matched: Ref<number | null>;
  creating: Ref<boolean>;
  operation: ComputedRef<BulkOperation | undefined>;
  selectionState: ComputedRef<string>;
  runtime: BulkCreateRuntime;
  clearError: () => void;
  clearFacetTimer: () => void;
  scheduleFacets: () => void;
  isInitialized: () => boolean;
}) {
  const { deps, draft, selection, catalog, facets, matched, creating, operation, selectionState, runtime } =
    options;

  function saveDraft() {
    try {
      deps.storage.setItem(draftKey, JSON.stringify(draft.value));
    } catch {
      /* Draft storage is best effort; intent storage remains mandatory. */
    }
  }

  function saveSelection() {
    try {
      if (selection.value) deps.storage.setItem(selectionKey, JSON.stringify(selection.value));
      else deps.storage.removeItem(selectionKey);
    } catch {
      /* The server selection remains recoverable through its request identity. */
    }
  }

  function restoreDraft(raw: unknown, saved: unknown) {
    const next = normalizedBulkDraft(deps.adapter, raw);
    draft.value = next.draft;
    const selected = record(saved);
    selection.value = typeof selected.id === 'string' ? (clone(selected) as Selection) : null;
    if (next.limited || hasSelectionOverrides(selection.value, draft.value.operation_key))
      selection.value = null;
    saveDraft();
    saveSelection();
  }

  function invalidate() {
    runtime.epoch++;
    runtime.pendingCreation = null;
    creating.value = false;
    selection.value = null;
    saveSelection();
  }

  function applySeed(value: BulkDraft) {
    invalidate();
    options.clearFacetTimer();
    restoreDraft(clone(value), null);
    matched.value = null;
    options.clearError();
    if (options.isInitialized()) options.scheduleFacets();
  }

  function setDraftField(key: 'name' | 'max_concurrency', value: string | number) {
    if (creating.value) return;
    if (key === 'name') draft.value.name = String(value);
    else draft.value.max_concurrency = Number(value);
    saveDraft();
  }

  function setOperation(key: string) {
    if (creating.value || draft.value.operation_key === key) return;
    draft.value.operation_key = key;
    invalidate();
    options.clearError();
    saveDraft();
  }

  function updateQuery(query: AccountQuerySpec) {
    if (creating.value) return;
    const next = deps.adapter.normalize({ ...query, limit: null });
    if (JSON.stringify(next) === JSON.stringify(draft.value.query)) return;
    draft.value.query = next;
    delete draft.value.requiresScopeReview;
    matched.value = null;
    invalidate();
    options.clearError();
    saveDraft();
    options.scheduleFacets();
  }

  function setQueryField(field: AccountFilterField | 'q' | 'archived', value: string | readonly string[]) {
    const query = clone(draft.value.query);
    if (['q', 'archived', 'date_from', 'date_to', 'plan'].includes(field))
      Object.assign(query, { [field]: value });
    else Object.assign(query.filters, { [field]: value });
    updateQuery(query);
  }

  function clearFilter(field: string) {
    if (field === 'plus_scope') {
      updateQuery({ ...draft.value.query, plus_scope: 'all' });
      return;
    }
    if (field === 'date') {
      updateQuery({ ...draft.value.query, date_from: '', date_to: '' });
      return;
    }
    setQueryField(
      field as AccountFilterField,
      field === 'archived' ? '0' : ['q', 'email', 'id'].includes(field) ? '' : [],
    );
  }

  function clearFilters() {
    if (creating.value) return;
    draft.value.source = null;
    draft.value.query = deps.adapter.normalize();
    delete draft.value.requiresScopeReview;
    matched.value = null;
    invalidate();
    options.clearError();
    saveDraft();
    options.scheduleFacets();
  }

  function facetLabel(group: string, value: string) {
    return deps.callbacks.facetLabel?.(group, value) || value;
  }

  function filterOptionGroups(key: AccountFilterKey) {
    return computeFilterOptionGroups(key, catalog.value, facets.value, draft.value.query, facetLabel);
  }

  function filterOptions(key: AccountFilterKey): FacetOption[] {
    return filterOptionGroups(key).flatMap((group) => group.options);
  }

  function parameters(): BulkRecord {
    const schema = operation.value?.parameter_schema;
    return schema?.timezone_offset_min || record(schema?.properties).timezone_offset_min
      ? { timezone_offset_min: new Date().getTimezoneOffset() }
      : {};
  }

  const reviewScope = computed(
    () => draft.value.requiresScopeReview && !['ready', 'preparing'].includes(selectionState.value),
  );
  const count = computed(() =>
    reviewScope.value
      ? 0
      : selectionState.value === 'ready'
        ? Number(selection.value?.target_count ?? selection.value?.total_count)
        : draft.value.source?.kind === 'ids'
          ? (draft.value.source.ids as unknown[]).length
          : draft.value.source
            ? null
            : matched.value,
  );
  const scopeLabel = computed(() => (reviewScope.value ? '待重新选择' : computeScopeLabel(draft.value)));
  const summary = computed(() =>
    reviewScope.value
      ? '需重新选择账号范围'
      : computeCreateSummary(creating.value, selectionState.value, count.value),
  );
  const hint = computed(() =>
    reviewScope.value
      ? scopeReviewHint
      : computeCreateHint(
          creating.value,
          selectionState.value,
          count.value,
          draft.value.source,
          matched.value,
        ),
  );
  const availabilityWarning = computed(() => computeAvailabilityWarning(operation.value));
  const chips = computed(() => computeQueryChips(draft.value.query, facetLabel, facets.value));

  return {
    count,
    scopeLabel,
    summary,
    hint,
    availabilityWarning,
    chips,
    saveDraft,
    saveSelection,
    restoreDraft,
    invalidate,
    applySeed,
    setDraftField,
    setOperation,
    setQueryField,
    clearFilter,
    clearFilters,
    filterOptionGroups,
    filterOptions,
    parameters,
  };
}
