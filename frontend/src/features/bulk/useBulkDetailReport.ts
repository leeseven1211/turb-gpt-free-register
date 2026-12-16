import type { ComputedRef, Ref, ShallowRef } from 'vue';
import { requestBulkBatchReport } from '../../api/bulkDetail';
import type { BulkDetailDependencies, BulkNavigation, BulkRecord } from './contracts';
import { object } from './bulkDetailPresentation';
import { errorMessage } from './bulkDetailTypes';
import type { BulkDetailRequestTracker } from './useBulkDetailRequests';

export function useBulkDetailReport(options: {
  deps: BulkDetailDependencies;
  navigation: Ref<BulkNavigation>;
  visible: Ref<boolean>;
  detail: ShallowRef<BulkRecord | null>;
  report: ShallowRef<BulkRecord | null>;
  reportOpen: Ref<boolean>;
  reportLoading: Ref<boolean>;
  reportError: Ref<string>;
  ended: ComputedRef<boolean>;
  controlRevision: ComputedRef<unknown>;
  hasReport: ComputedRef<boolean>;
  scopeKey: () => string;
  requests: BulkDetailRequestTracker;
}) {
  const {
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
    requests,
  } = options;

  let reportLoadedAt = 0;
  let reportControlRevision: unknown;
  let reportPending: Promise<void> | null = null,
    reportPendingKey = '';

  function clearPending() {
    reportPending = null;
    reportPendingKey = '';
  }

  function resetState() {
    report.value = null;
    reportLoadedAt = 0;
    reportControlRevision = undefined;
    reportError.value = '';
    reportLoading.value = false;
  }

  function refreshReport(force = false, silent = !force && !!report.value): Promise<void> {
    if (!visible.value || navigation.value.view !== 'detail' || !reportOpen.value || !hasReport.value)
      return Promise.resolve();
    const key = options.scopeKey();
    if (reportPending && reportPendingKey === key) {
      if (!silent) reportLoading.value = true;
      return reportPending;
    }
    const complete = ended.value || object(detail.value?.selected_round).state === 'completed';
    const finalFresh =
      complete &&
      report.value?.phase === 'completed' &&
      report.value.summary_revision === detail.value?.summary_revision &&
      reportControlRevision === controlRevision.value;
    if (
      !force &&
      (finalFresh ||
        (!complete && (report.value || reportError.value) && deps.now() - reportLoadedAt < 10000))
    )
      return Promise.resolve();
    const request = requests.begin('report');
    const requestedRevision = controlRevision.value;
    const requestedSummary = detail.value?.summary_revision;
    reportLoading.value = !silent || !report.value;
    let refreshAgain = false;
    const trackedRef: { promise?: Promise<void> } = {};
    const pending = (async () => {
      try {
        const { batch_id, round_id } = navigation.value;
        const data = await requestBulkBatchReport(
          deps.api,
          { batchId: batch_id, roundId: round_id },
          request.signal,
        );
        if (!requests.valid('report', request)) return;
        report.value = data;
        reportError.value = '';
        reportControlRevision = requestedRevision;
        const nowComplete = ended.value || object(detail.value?.selected_round).state === 'completed';
        refreshAgain =
          nowComplete &&
          (requestedSummary !== detail.value?.summary_revision ||
            requestedRevision !== controlRevision.value);
      } catch (cause) {
        if (requests.valid('report', request)) reportError.value = errorMessage(cause);
      } finally {
        if (requests.valid('report', request)) {
          reportLoading.value = false;
          reportLoadedAt = deps.now();
        }
        request.finish();
      }
      if (refreshAgain) {
        if (reportPending === trackedRef.promise) {
          reportPending = null;
          reportPendingKey = '';
        }
        void refreshReport(false, true);
      }
    })();
    const tracked = pending.finally(() => {
      if (reportPending === tracked) {
        reportPending = null;
        reportPendingKey = '';
      }
    });
    trackedRef.promise = tracked;
    reportPending = tracked;
    reportPendingKey = key;
    return tracked;
  }

  function openReport() {
    if (!visible.value || navigation.value.view !== 'detail' || !hasReport.value) return Promise.resolve();
    reportOpen.value = true;
    return refreshReport(Boolean(reportError.value));
  }

  function closeReport() {
    reportOpen.value = false;
    requests.abort('report');
    reportLoading.value = false;
  }

  return {
    clearPending,
    resetState,
    refreshReport,
    openReport,
    closeReport,
  };
}
