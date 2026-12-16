import type { Ref, ShallowRef } from 'vue';
import {
  requestBulkBatchDetail,
  requestBulkBatchRounds,
  requestBulkBatchTargets,
} from '../../api/bulkDetail';
import {
  bulkId,
  type BulkDetailDependencies,
  type BulkNavigation,
  type BulkPageData,
  type BulkRecord,
} from './contracts';
import { object, targetId } from './bulkDetailPresentation';
import { errorMessage } from './bulkDetailTypes';
import type { BulkDetailRequestTracker } from './useBulkDetailRequests';

export function useBulkDetailReads(options: {
  deps: BulkDetailDependencies;
  navigation: Ref<BulkNavigation>;
  targetQuery: Ref<string>;
  visible: Ref<boolean>;
  detail: ShallowRef<BulkRecord | null>;
  targets: ShallowRef<BulkPageData | null>;
  report: ShallowRef<BulkRecord | null>;
  rounds: ShallowRef<BulkRecord[]>;
  roundsCursor: Ref<string | null>;
  pendingRound: Ref<string | null>;
  loading: Ref<boolean>;
  targetsLoading: Ref<boolean>;
  roundsLoading: Ref<boolean>;
  error: Ref<string>;
  targetError: Ref<string>;
  scopeKey: () => string;
  navigationKey: () => string;
  requests: BulkDetailRequestTracker;
  refreshReport: (force?: boolean, silent?: boolean) => Promise<void>;
}) {
  const {
    deps,
    navigation,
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
    requests,
  } = options;

  let roundsStarted = false;
  let detailPending: Promise<void> | null = null,
    detailPendingKey = '';
  let targetsPending: Promise<void> | null = null,
    targetsPendingKey = '';

  function clearPending(kind: string) {
    if (kind === 'detail') {
      detailPending = null;
      detailPendingKey = '';
    }
    if (kind === 'targets') {
      targetsPending = null;
      targetsPendingKey = '';
    }
  }

  function resetScopeReads() {
    detail.value = null;
    targets.value = null;
    rounds.value = [];
    roundsCursor.value = null;
    roundsStarted = false;
    error.value = '';
    targetError.value = '';
    loading.value = false;
    targetsLoading.value = false;
    roundsLoading.value = false;
    pendingRound.value = null;
  }

  function mergeRounds(items: unknown) {
    const merged = new Map(rounds.value.map((round) => [bulkId(round.id), round]));
    if (Array.isArray(items))
      for (const round of items) {
        const row = object(round);
        merged.set(bulkId(row.id), row);
      }
    rounds.value = [...merged.values()].sort((a, b) => Number(b.round_no) - Number(a.round_no));
  }

  function loadTargets(silent = false): Promise<void> {
    if (!visible.value || navigation.value.view !== 'detail') return Promise.resolve();
    const key = options.navigationKey();
    if (targetsPending && targetsPendingKey === key) {
      if (!silent) targetsLoading.value = true;
      return targetsPending;
    }
    const request = requests.begin('targets');
    targetsLoading.value = !silent || !targets.value;
    if (!silent) targetError.value = '';
    const pending = (async () => {
      try {
        const { batch_id, round_id, cursor, result_state } = navigation.value;
        const data = await requestBulkBatchTargets<BulkPageData>(
          deps.api,
          {
            batchId: batch_id,
            roundId: round_id,
            cursor,
            resultState: result_state,
            q: options.targetQuery.value || undefined,
          },
          request.signal,
        );
        if (requests.valid('targets', request)) {
          targetError.value = '';
          for (const row of data.items) targetId(row);
          targets.value = data;
        }
      } catch (cause) {
        if (requests.valid('targets', request)) targetError.value = errorMessage(cause);
      } finally {
        if (requests.valid('targets', request)) targetsLoading.value = false;
        request.finish();
      }
    })();
    targetsPending = pending;
    targetsPendingKey = key;
    return pending.finally(() => {
      if (targetsPending === pending) {
        targetsPending = null;
        targetsPendingKey = '';
      }
    });
  }

  async function readDetail(force = false) {
    if (
      requests.isDisposed() ||
      !visible.value ||
      navigation.value.view !== 'detail' ||
      !navigation.value.batch_id
    )
      return;
    const showLoading = force || !detail.value;
    const request = requests.begin('detail');
    loading.value = showLoading;
    if (force) error.value = '';
    try {
      const { batch_id, round_id } = navigation.value;
      const data = await requestBulkBatchDetail(
        deps.api,
        { batchId: batch_id, roundId: round_id },
        request.signal,
      );
      if (!requests.valid('detail', request)) return;
      error.value = '';
      const previousRevision = detail.value?.summary_revision;
      detail.value = data;
      mergeRounds(data.rounds_head);
      if (data.selected_round) mergeRounds([data.selected_round]);
      if (!roundsStarted)
        roundsCursor.value = typeof data.rounds_next_cursor === 'string' ? data.rounds_next_cursor : null;
      if (pendingRound.value) {
        const pending = rounds.value.find((round) => round.id === pendingRound.value);
        if (pending && pending.state !== 'preparing') {
          pendingRound.value = null;
          if (pending.state === 'failed') {
            const code = pending.preparation_error_code;
            deps.callbacks.notify(`重跑名单准备失败${code ? `（${code}）` : ''}。`);
          } else if (pending.completion_reason === 'cancelled_before_freeze') {
            deps.callbacks.notify('重跑准备已取消，当前结果归属不变。');
          } else {
            deps.callbacks.notify('重跑名单已固定，可以切换查看新轮次。');
          }
        }
      }
      void options.refreshReport(force, !force && !!report.value);
      if (force || !targets.value || previousRevision !== data.summary_revision) await loadTargets(!force);
    } catch (cause) {
      if (requests.valid('detail', request)) error.value = errorMessage(cause);
    } finally {
      if (requests.valid('detail', request)) loading.value = false;
      request.finish();
    }
  }

  function refresh(force = false): Promise<void> {
    if (
      requests.isDisposed() ||
      !visible.value ||
      navigation.value.view !== 'detail' ||
      !navigation.value.batch_id
    )
      return Promise.resolve();
    const showLoading = force || !detail.value;
    if (detailPending && detailPendingKey === options.scopeKey()) {
      if (showLoading) loading.value = true;
      return detailPending;
    }
    detailPendingKey = options.scopeKey();
    const pending = readDetail(force).finally(() => {
      if (detailPending === pending) {
        detailPending = null;
        detailPendingKey = '';
      }
    });
    detailPending = pending;
    return pending;
  }

  async function moreRounds() {
    if (!visible.value || navigation.value.view !== 'detail' || !roundsCursor.value || roundsLoading.value)
      return;
    const request = requests.begin('rounds');
    roundsLoading.value = true;
    try {
      const data = await requestBulkBatchRounds<BulkPageData>(
        deps.api,
        navigation.value.batch_id,
        roundsCursor.value,
        request.signal,
      );
      if (requests.valid('rounds', request)) {
        mergeRounds(data.items);
        roundsCursor.value = data.page.has_more ? data.page.next_cursor || null : null;
        roundsStarted = true;
      }
    } catch (cause) {
      if (requests.valid('rounds', request)) {
        const msg = errorMessage(cause);
        deps.callbacks.notify(/失败|错误/.test(msg) ? msg : `加载更多轮次失败：${msg}`);
      }
    } finally {
      if (requests.valid('rounds', request)) roundsLoading.value = false;
      request.finish();
    }
  }

  return {
    clearPending,
    resetScopeReads,
    loadTargets,
    refresh,
    moreRounds,
  };
}
