import { computed, reactive } from 'vue';
import { ApiError } from '../../api/client';
import type { EmailApi } from '../../api/email';
import type {
  ButlerBatch,
  ButlerFilters,
  ButlerPreview,
  ButlerRequest,
  EmailMountDependencies,
  EmailStorage,
} from './contracts';
import { message } from './presentation';
import { providers } from './butlerLabels';
import {
  BUTLER_IMPORT_STORAGE_KEY,
  readPersistedButlerImport,
  writePersistedButlerImport,
} from './butlerImportPersistence';
import {
  batchRevision,
  formatBatchDetails,
  formatBatchTitle,
  formatPreviewAvailability,
  isRunningBatchStatus,
  isSuccessfulBatchStatus,
} from './butlerImportPresentation';
import { createButlerPreviewController } from './butlerImportPreview';
import { createButlerPollingController } from './butlerImportPolling';

export { BUTLER_IMPORT_STORAGE_KEY };

export function useButlerImport(
  api: EmailApi,
  deps: EmailMountDependencies,
  runtime: { storage: EmailStorage; uuid?: () => string; now?: () => number },
) {
  const state = reactive({
    open: false,
    filters: { provider: 'icloud_hme', count: 10 } as ButlerFilters,
    providers: [...providers],
    preview: null as ButlerPreview | null,
    request: null as ButlerRequest | null,
    batch: null as ButlerBatch | null,
    busy: false,
    polling: false,
    previewing: false,
    error: '',
    storageError: false,
    resumePending: null as string | null,
  });
  let active = false,
    disposed = false;
  const now = runtime.now || Date.now,
    eligible = () => active && !document.hidden && !disposed;

  try {
    const restored = readPersistedButlerImport(runtime.storage);
    if (restored) {
      state.request = restored.request;
      if (restored.filters) state.filters = restored.filters;
      if (restored.batch) state.batch = restored.batch;
      if (restored.resumePending) state.resumePending = restored.resumePending;
    }
  } catch {
    state.storageError = true;
    state.error = '无法读取浏览器中的导入记录；请先恢复浏览器存储后再导入。';
  }

  const isRunning = computed(() => isRunningBatchStatus(state.batch?.status));
  const canReset = computed(
    () =>
      state.batch?.status === 'cancelled' ||
      (!!state.batch &&
        !state.batch.can_retry &&
        !Number(state.batch.unknown || state.batch.internal_unknown_count || 0) &&
        ['completed', 'succeeded', 'done', 'partial', 'partial_success', 'failed', 'rejected'].includes(
          state.batch.status,
        )),
  );
  const canRetry = computed(
    () =>
      !!state.request &&
      !state.busy &&
      !state.polling &&
      state.batch?.status !== 'cancelled' &&
      !isRunning.value &&
      !state.resumePending &&
      (!state.batch || state.batch.can_retry === true),
  );
  const canCancel = computed(
    () =>
      !!state.batch &&
      state.batch.can_cancel !== false &&
      state.batch.status !== 'cancelled' &&
      !isSuccessfulBatchStatus(state.batch.status),
  );
  const batchTitle = computed(() => formatBatchTitle(state.batch, state.busy, state.resumePending));
  const batchDetails = computed(() => formatBatchDetails(state.batch, isRunning.value, state.resumePending));
  const availability = computed(() => formatPreviewAvailability(state.preview));

  const pollingCtrl = createButlerPollingController(
    api,
    deps,
    runtime.storage,
    now,
    state,
    isRunning,
    eligible,
  );
  const previewCtrl = createButlerPreviewController(api, state, eligible, pollingCtrl.poll);

  function stopReads() {
    previewCtrl.invalidatePreview();
    pollingCtrl.stopPolling();
  }

  async function retry() {
    if (
      state.busy ||
      state.polling ||
      !state.request ||
      state.batch?.status === 'cancelled' ||
      (state.batch && !state.batch.can_retry)
    )
      return;
    const request = { request_id: state.request.request_id, preview_token: state.request.preview_token },
      batch = state.batch;
    state.busy = true;
    state.error = '';
    try {
      const data = await (batch ? api.retryBatch(batch.batch_id, request) : api.createBatch(request));
      if (batch) state.resumePending = batchRevision(batch);
      pollingCtrl.accept(data);
    } catch (cause) {
      if (
        !state.batch &&
        cause instanceof ApiError &&
        [
          'import_preview_not_found',
          'import_preview_expired',
          'import_preview_empty',
          'import_snapshot_conflict',
        ].includes(cause.code)
      ) {
        try {
          runtime.storage.removeItem(BUTLER_IMPORT_STORAGE_KEY);
          state.request = null;
          previewCtrl.invalidatePreview();
          state.error = `导入尚未开始：${message(cause)}。请重新预览。`;
        } catch {
          state.error = '导入尚未开始，但原记录暂未清除；请恢复浏览器存储后重试原请求。';
        }
      } else
        state.error = `导入请求失败：${message(cause)}。请${state.batch ? '继续原批次' : '重试原请求'}恢复，已保留原编号。`;
    } finally {
      state.busy = false;
      pollingCtrl.schedulePoll();
    }
  }

  async function apply() {
    if (state.busy || state.request || !state.preview || state.preview.selected < 1) return;
    if (JSON.stringify(state.filters) !== JSON.stringify(state.preview.filters)) {
      previewCtrl.invalidatePreview();
      state.error = '筛选已变化，请刷新可用数量。';
      return;
    }
    try {
      if (state.storageError) throw new Error('storage');
      state.request = {
        request_id: (runtime.uuid || (() => crypto.randomUUID()))(),
        preview_token: state.preview.preview_token,
        filters: { ...state.filters },
      };
      writePersistedButlerImport(runtime.storage, state);
    } catch {
      state.request = null;
      state.error = '无法保存导入请求，请启用浏览器本地存储后重试。';
      return;
    }
    await retry();
  }

  async function cancel() {
    if (state.busy || !canCancel.value || !state.batch) return;
    const id = state.batch.batch_id;
    state.busy = true;
    state.error = '';
    try {
      const data = await api.cancelBatch(id);
      pollingCtrl.accept(data);
      if (data.batch.status !== 'cancelled' && !isSuccessfulBatchStatus(data.batch.status))
        throw new Error('服务端未返回终止回执');
      pollingCtrl.stopPolling();
    } catch (cause) {
      state.error = `终止请求失败：${message(cause)}。已保留原批次，请重试终止或查看原批次状态。`;
    } finally {
      state.busy = false;
      pollingCtrl.schedulePoll();
    }
  }

  async function reset() {
    if (!canReset.value || state.busy || state.polling) return;
    try {
      runtime.storage.removeItem(BUTLER_IMPORT_STORAGE_KEY);
    } catch {
      state.error = '无法清除上次导入记录，请恢复浏览器存储后重试。';
      return;
    }
    stopReads();
    state.request = null;
    state.batch = null;
    state.resumePending = null;
    state.error = '';
    pollingCtrl.resetRefreshState();
    await previewCtrl.preview();
  }

  window.addEventListener('storage', pollingCtrl.storageChanged);
  return {
    state,
    isRunning,
    canReset,
    canRetry,
    canCancel,
    batchTitle,
    batchDetails,
    availability,
    open: previewCtrl.open,
    close: previewCtrl.close,
    preview: previewCtrl.preview,
    changeFilters: previewCtrl.changeFilters,
    apply,
    retry,
    poll: pollingCtrl.poll,
    cancel,
    reset,
    setActive(value: boolean) {
      if (disposed || value === active) return;
      active = value;
      if (!value) stopReads();
      else if (state.batch) void pollingCtrl.poll();
      else if (state.open && !state.request) void previewCtrl.open();
    },
    dispose() {
      disposed = true;
      stopReads();
      window.removeEventListener('storage', pollingCtrl.storageChanged);
    },
  };
}
