import type { ComputedRef, Ref } from 'vue';
import { BulkApiError } from '../../api/bulk';
import {
  bulkId,
  type BulkCreateDependencies,
  type BulkDraft,
  type BulkOperation,
  type BulkRecord,
} from './contracts';
import {
  aborted,
  clone,
  formatBulkCreateFailure,
  hasSelectionOverrides,
  scopeReviewHint,
  type Selection,
} from './bulkCreatePresentation';
import type { BulkCreateRuntime } from './useBulkCreateDraft';

export function useBulkCreateSubmit(options: {
  deps: BulkCreateDependencies;
  draft: Ref<BulkDraft>;
  selection: Ref<Selection | null>;
  creating: Ref<boolean>;
  recovering: Ref<boolean>;
  error: Ref<string>;
  errorField: Ref<string>;
  existingBatchId: Ref<string>;
  pendingRevision: Ref<number>;
  operation: ComputedRef<BulkOperation | undefined>;
  configRevision: ComputedRef<string>;
  selectionState: ComputedRef<string>;
  concurrencyMax: ComputedRef<number>;
  runtime: BulkCreateRuntime;
  clearError: () => void;
  report: (value: unknown, prefix?: string) => void;
  saveDraft: () => void;
  saveSelection: () => void;
  parameters: () => BulkRecord;
  isVisible: () => boolean;
  isInitialized: () => boolean;
  initialize: () => Promise<void>;
  loadCatalog: (force?: boolean) => Promise<void>;
  loadFacets: () => Promise<void>;
  pollSelection: () => Promise<void>;
}) {
  const {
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
  } = options;

  let refreshPromise: { epoch: number; promise: Promise<void> } | null = null,
    advancingEpoch: number | null = null;

  async function creationFailure(failure: unknown, currentEpoch: number) {
    if (aborted(failure) || runtime.disposed || currentEpoch !== runtime.epoch) return;
    runtime.pendingCreation = null;
    creating.value = false;
    const detail = failure as BulkApiError;
    if (detail.code === 'selection_consumed' && detail.details?.existing_batch_id) {
      options.clearError();
      existingBatchId.value = String(detail.details.existing_batch_id);
      deps.callbacks.notify(
        `${formatBulkCreateFailure(failure, '创建失败：')}，批次 #${existingBatchId.value}`,
      );
      return;
    }
    if (['config_revision_changed', 'selection_settings_mismatch'].includes(detail.code)) {
      selection.value = null;
      options.saveSelection();
      error.value = '';
      errorField.value = '';
      try {
        await options.loadCatalog(true);
      } catch (reloadFailure) {
        options.report(reloadFailure, '配置读取失败：');
      }
      if (!runtime.disposed && currentEpoch === runtime.epoch)
        deps.callbacks.notify('配置已更新，请重新创建批次。');
      return;
    }
    if (detail.code === 'selection_expired') {
      selection.value = null;
      options.saveSelection();
    }
    options.report(failure, '创建失败：');
  }

  async function advanceCreation() {
    const pending = runtime.pendingCreation;
    if (
      !pending ||
      pending.epoch !== runtime.epoch ||
      advancingEpoch === runtime.epoch ||
      runtime.disposed ||
      !options.isVisible()
    )
      return;
    const currentEpoch = runtime.epoch;
    advancingEpoch = currentEpoch;
    try {
      if (selectionState.value === 'preparing') return;
      const fixed = selection.value;
      if (!fixed || selectionState.value !== 'ready')
        throw new BulkApiError(
          fixed?.error?.message || fixed?.error_detail?.message || '账号范围准备失败，请重试',
          0,
          fixed?.error_code || 'selection_preparation_failed',
        );
      if (Number(fixed.target_count ?? fixed.total_count) <= 0)
        throw new BulkApiError('没有匹配账号，请调整筛选条件', 0, 'selection_empty');
      const op = operation.value;
      if (!op) throw new BulkApiError('没有可用的批量操作', 0, 'operation_unavailable');
      const body = {
        name: draft.value.name,
        selection_id: bulkId(fixed.id),
        selection_revision: fixed.selection_revision,
        operation: { key: op.key, version: op.version || 1 },
        expected_config_revision: fixed.config_revision || configRevision.value,
        parameters: fixed.request_parameters || options.parameters(),
        execution: { max_concurrency: Number(draft.value.max_concurrency), start_paused: pending.paused },
      };
      const result = await deps.intents.submit('create', '/batches', body);
      const batchId = bulkId(result.id || result.batch_id);
      if (runtime.disposed || currentEpoch !== runtime.epoch) {
        deps.callbacks.notify(`原批次 #${batchId} 已创建${pending.paused ? '并暂停' : ''}`);
        return;
      }
      selection.value = null;
      options.saveSelection();
      runtime.pendingCreation = null;
      creating.value = false;
      const visible = options.isVisible();
      deps.callbacks.notify(
        !visible
          ? `原批次 #${batchId} 已创建${pending.paused ? '并暂停' : ''}`
          : pending.paused
            ? '批次已创建并暂停，可在详情继续执行'
            : '批次已受理，正在后台提交目标',
      );
      if (visible) deps.callbacks.navigate('detail', { batch_id: batchId });
    } catch (failure) {
      await creationFailure(failure, currentEpoch);
    } finally {
      pendingRevision.value++;
      if (advancingEpoch === currentEpoch) advancingEpoch = null;
    }
  }

  async function createBatch(paused = false) {
    if (creating.value || recovering.value || runtime.disposed || !options.isVisible()) return;
    options.clearError();
    const concurrency = Number(draft.value.max_concurrency);
    if (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > concurrencyMax.value) {
      options.report(
        new BulkApiError(
          `本批并发上限需为 1–${concurrencyMax.value} 的整数`,
          0,
          'invalid_concurrency',
          {},
          'max_concurrency',
        ),
      );
      return;
    }
    if (draft.value.name.length > 120) {
      options.report(new BulkApiError('批次名称最多 120 个字符', 0, 'invalid_name', {}, 'name'));
      return;
    }
    if (!operation.value) {
      options.report(new BulkApiError('请先读取可用的批量操作', 0, 'operation_unavailable'));
      return;
    }
    if (hasSelectionOverrides(selection.value, draft.value.operation_key)) {
      selection.value = null;
      options.saveSelection();
    }
    const currentEpoch = runtime.epoch;
    runtime.pendingCreation = { epoch: currentEpoch, paused };
    creating.value = true;
    try {
      if (!['ready', 'preparing'].includes(selectionState.value)) {
        if (draft.value.requiresScopeReview) {
          throw new BulkApiError(scopeReviewHint, 0, 'query_invalid');
        }
        const op = operation.value,
          body = {
            operation: { key: op.key, version: op.version || 1 },
            source: clone(
              draft.value.source || {
                kind: 'query',
                query: deps.adapter.normalize({ ...draft.value.query, limit: null }),
              },
            ),
            parameters: options.parameters(),
            expected_config_revision: configRevision.value,
          };
        const result = await deps.intents.submit<Selection>('selection', '/selections', body);
        if (runtime.disposed || currentEpoch !== runtime.epoch) return;
        selection.value = {
          ...result,
          request_parameters: body.parameters,
          config_revision: body.expected_config_revision,
        };
        options.saveSelection();
        options.saveDraft();
      }
      if (selectionState.value === 'preparing') await options.pollSelection();
      if (!runtime.disposed && currentEpoch === runtime.epoch) await advanceCreation();
    } catch (failure) {
      await creationFailure(failure, currentEpoch);
    } finally {
      pendingRevision.value++;
    }
  }

  async function refresh(force = false) {
    if (runtime.disposed || !options.isVisible()) return;
    if (refreshPromise?.epoch === runtime.epoch) return refreshPromise.promise;
    const currentEpoch = runtime.epoch,
      promise = (async () => {
        const first = !options.isInitialized();
        if (first) await options.initialize();
        if (
          runtime.disposed ||
          !options.isVisible() ||
          !options.isInitialized() ||
          currentEpoch !== runtime.epoch
        )
          return;
        try {
          if (force) await options.loadCatalog(true);
          if (!first) {
            if (selection.value) await options.pollSelection();
            else await options.loadFacets();
          }
          if (currentEpoch === runtime.epoch) await advanceCreation();
        } catch (failure) {
          if (!aborted(failure) && currentEpoch === runtime.epoch) {
            if (runtime.pendingCreation) await creationFailure(failure, currentEpoch);
            else options.report(failure, '读取账号范围失败：');
          }
        }
      })();
    refreshPromise = { epoch: currentEpoch, promise };
    try {
      await promise;
    } finally {
      if (refreshPromise?.promise === promise) refreshPromise = null;
    }
  }

  return { createBatch, refresh };
}
