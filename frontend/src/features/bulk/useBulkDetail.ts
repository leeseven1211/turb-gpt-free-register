import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue';
import type { BulkDetailDependencies, BulkNavigation, BulkPageData, BulkRecord } from './contracts';
import { countsOf, object, operationKey, operationNames } from './bulkDetailPresentation';
import type { BulkConfirmation } from './bulkDetailTypes';
import { createBulkDetailRequests } from './useBulkDetailRequests';
import { useBulkDetailReport } from './useBulkDetailReport';
import { useBulkDetailReads } from './useBulkDetailReads';
import { useBulkDetailActions } from './useBulkDetailActions';

export type { BulkConfirmation };

export function useBulkDetail(
  getNavigation: () => BulkNavigation,
  deps: BulkDetailDependencies,
  initialVisible = getNavigation().view === 'detail',
) {
  const navigation = ref({ ...getNavigation() });
  const visible = ref(initialVisible);
  const detail = shallowRef<BulkRecord | null>(null),
    targets = shallowRef<BulkPageData | null>(null),
    report = shallowRef<BulkRecord | null>(null);
  const rounds = shallowRef<BulkRecord[]>([]),
    roundsCursor = ref<string | null>(null);
  const selected = ref(new Set<string>()),
    previousCursors = ref<string[]>([]),
    pendingRound = ref<string | null>(null);
  const reportOpen = ref(false);
  const loading = ref(false),
    targetsLoading = ref(false),
    reportLoading = ref(false),
    roundsLoading = ref(false),
    writing = ref(false);
  const error = ref(''),
    targetError = ref(''),
    reportError = ref('');
  const confirmation = shallowRef<BulkConfirmation | null>(null);

  const targetQuery = ref('');
  let skipTargetWatch = false;
  const scopeKey = () => `${navigation.value.batch_id || ''}:${navigation.value.round_id || ''}`;
  const targetKey = () => `${scopeKey()}:${navigation.value.result_state || ''}:${targetQuery.value}`;
  const navigationKey = () => `${targetKey()}:${navigation.value.cursor || ''}`;

  const counts = computed(() => countsOf(detail.value?.summary || detail.value?.counts));
  const controlState = computed(() => object(detail.value?.control));
  const controlRevision = computed(() => controlState.value.revision ?? detail.value?.control_revision);
  const ended = computed(() =>
    ['ended', 'completed'].includes(String(controlState.value.state || detail.value?.control_state)),
  );
  const paused = computed(() => Boolean(controlState.value.paused || detail.value?.is_paused));
  const needsPolling = computed(
    () =>
      visible.value &&
      navigation.value.view === 'detail' &&
      (!ended.value || Boolean(pendingRound.value) || Boolean(controlState.value.pending)),
  );
  const hasReport = computed(() => Object.hasOwn(operationNames, operationKey(detail.value)));

  const detailRefs: {
    reads?: ReturnType<typeof useBulkDetailReads>;
    report?: ReturnType<typeof useBulkDetailReport>;
  } = {};

  const requests = createBulkDetailRequests((kind) => {
    detailRefs.reads?.clearPending(kind);
    if (kind === 'report') detailRefs.report?.clearPending();
  });

  const reportApi = useBulkDetailReport({
    deps,
    navigation,
    visible,
    detail,
    report,
    reportOpen,
    reportLoading,
    reportError,
    ended,
    controlRevision,
    hasReport,
    scopeKey,
    requests,
  });
  detailRefs.report = reportApi;

  const readsApi = useBulkDetailReads({
    deps,
    navigation,
    targetQuery,
    visible,
    detail,
    targets,
    report,
    rounds,
    roundsCursor,
    pendingRound,
    loading,
    targetsLoading,
    roundsLoading,
    error,
    targetError,
    scopeKey,
    navigationKey,
    requests,
    refreshReport: reportApi.refreshReport,
  });
  detailRefs.reads = readsApi;

  const actionsApi = useBulkDetailActions({
    deps,
    navigation,
    targetQuery,
    setTargetQueryValue: (value: string) => {
      skipTargetWatch = Boolean(navigation.value.cursor);
      targetQuery.value = value;
      skipTargetWatch = false;
    },
    visible,
    detail,
    targets,
    selected,
    previousCursors,
    pendingRound,
    targetsLoading,
    writing,
    confirmation,
    counts,
    controlState,
    ended,
    paused,
    navigationKey,
    requests,
    refresh: readsApi.refresh,
  });

  function setVisible(value: boolean) {
    visible.value = value;
    if (!value) {
      requests.abort('detail', 'targets', 'report', 'rounds');
      loading.value = false;
      targetsLoading.value = false;
      reportLoading.value = false;
      roundsLoading.value = false;
      confirmation.value = null;
    }
  }

  watch(
    getNavigation,
    (value) => {
      if (JSON.stringify(value) !== JSON.stringify(navigation.value)) {
        previousCursors.value = [];
        navigation.value = { ...value };
      }
    },
    { deep: true, flush: 'sync' },
  );
  watch(
    () => navigation.value.view,
    (value) => {
      if (value !== 'detail') {
        reportApi.closeReport();
        setVisible(false);
      }
    },
    { flush: 'sync' },
  );
  watch(
    () => [scopeKey(), targetKey(), navigation.value.cursor || '', navigation.value.batch_id],
    (current, old) => {
      if (skipTargetWatch) return;
      confirmation.value = null;
      if (!old || current[0] !== old[0]) {
        if (targetQuery.value) {
          skipTargetWatch = true;
          targetQuery.value = '';
          skipTargetWatch = false;
        }
        if (current[3] !== old?.[3]) reportOpen.value = false;
        requests.abort('detail', 'targets', 'report', 'rounds');
        readsApi.resetScopeReads();
        reportApi.resetState();
        actionsApi.clearSelection();
        previousCursors.value = [];
        void readsApi.refresh();
      } else {
        if (current[1] !== old[1]) {
          actionsApi.clearSelection();
          previousCursors.value = [];
        }
        targets.value = null;
        void readsApi.loadTargets();
      }
    },
    { immediate: true, flush: 'sync' },
  );
  onScopeDispose(() => {
    requests.dispose();
    confirmation.value = null;
  });

  return {
    navigation,
    targetQuery,
    detail,
    targets,
    report,
    reportOpen,
    rounds,
    roundsCursor,
    selected,
    pendingRound,
    loading,
    targetsLoading,
    reportLoading,
    roundsLoading,
    writing,
    error,
    targetError,
    reportError,
    confirmation,
    counts,
    ended,
    paused,
    needsPolling,
    hasReport,
    hasPrevious: actionsApi.hasPrevious,
    nextCursor: actionsApi.nextCursor,
    controlDisabled: actionsApi.controlDisabled,
    refresh: readsApi.refresh,
    loadTargets: readsApi.loadTargets,
    openReport: reportApi.openReport,
    closeReport: reportApi.closeReport,
    refreshReport: reportApi.refreshReport,
    moreRounds: readsApi.moreRounds,
    next: actionsApi.next,
    previous: actionsApi.previous,
    first: actionsApi.first,
    setFilter: actionsApi.setFilter,
    setRound: actionsApi.setRound,
    setTargetQuery: actionsApi.setTargetQuery,
    toggleTarget: actionsApi.toggleTarget,
    selectPage: actionsApi.selectPage,
    clearSelection: actionsApi.clearSelection,
    retryCount: actionsApi.retryCount,
    retry: actionsApi.retry,
    control: actionsApi.control,
    confirm: actionsApi.confirm,
    cancelConfirmation: actionsApi.cancelConfirmation,
    copyBatch: actionsApi.copyBatch,
    setVisible,
  };
}
