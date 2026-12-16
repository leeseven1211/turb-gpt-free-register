import type { ComputedRef } from 'vue';
import { isAbort } from '../../api/client';
import type { EmailApi } from '../../api/email';
import type {
  BatchResponse,
  ButlerBatch,
  ButlerRequest,
  EmailMountDependencies,
  EmailStorage,
} from './contracts';
import {
  BUTLER_IMPORT_STORAGE_KEY,
  isPersistedBatchCancelled,
  writePersistedButlerImport,
} from './butlerImportPersistence';
import { batchRevision, isRunningBatchStatus } from './butlerImportPresentation';
import { message } from './presentation';

export interface ButlerPollingState {
  request: ButlerRequest | null;
  batch: ButlerBatch | null;
  busy: boolean;
  polling: boolean;
  error: string;
  resumePending: string | null;
}

export function createButlerPollingController(
  api: EmailApi,
  deps: EmailMountDependencies,
  storage: EmailStorage,
  now: () => number,
  state: ButlerPollingState,
  isRunning: ComputedRef<boolean>,
  eligible: () => boolean,
) {
  let pollVersion = 0;
  let pollController: AbortController | undefined;
  let pollTimer: ReturnType<typeof setTimeout> | undefined;
  let pollPromise: Promise<void> | null = null;
  let refreshed = -1;
  let lastRefresh = 0;
  let refreshPromise: Promise<void> | null = null;

  function stopPolling() {
    pollVersion++;
    pollController?.abort();
    pollController = undefined;
    pollPromise = null;
    state.polling = false;
    clearTimeout(pollTimer);
  }

  function resetRefreshState() {
    refreshed = -1;
    lastRefresh = 0;
  }

  function schedulePoll() {
    clearTimeout(pollTimer);
    if (
      eligible() &&
      state.batch &&
      state.batch.status !== 'cancelled' &&
      (isRunning.value || state.resumePending)
    ) {
      pollTimer = setTimeout(() => void poll(), 2000);
    }
  }

  function refreshInventory() {
    const imported = Number(state.batch?.imported || 0);
    if (
      !imported ||
      imported === refreshed ||
      refreshPromise ||
      (isRunning.value && refreshed >= 0 && now() - lastRefresh < 15000)
    )
      return;
    refreshPromise = Promise.resolve()
      .then(() => deps.onInventoryChanged())
      .then(
        () => {
          refreshed = imported;
        },
        (cause) => {
          state.error = `邮箱已导入，但显示未完全刷新：${message(cause)}`;
        },
      )
      .finally(() => {
        refreshPromise = null;
        lastRefresh = now();
        if (!isRunning.value && Number(state.batch?.imported || 0) !== imported) refreshInventory();
      });
  }

  function accept(data: BatchResponse) {
    if (!data.batch?.batch_id) throw new Error('服务端未返回导入批次');
    if (state.batch && state.batch.batch_id !== data.batch.batch_id)
      throw new Error('服务端返回了不同批次，保留原批次恢复原请求');
    const cancelled =
      state.batch?.status === 'cancelled' || isPersistedBatchCancelled(storage, data.batch.batch_id);
    const batch = cancelled
      ? { ...data.batch, status: 'cancelled', can_retry: false, can_cancel: false }
      : data.batch;
    if (
      state.resumePending &&
      (isRunningBatchStatus(batch.status) || batchRevision(batch) !== state.resumePending)
    )
      state.resumePending = null;
    state.batch = batch;
    if (batch.status === 'cancelled') {
      state.resumePending = null;
      pollVersion++;
      pollController?.abort();
      state.polling = false;
      clearTimeout(pollTimer);
    }
    try {
      writePersistedButlerImport(storage, state);
    } catch {
      state.error = '原请求已保存，批次编号暂未写入浏览器；重开后将恢复原请求。';
    }
    refreshInventory();
  }

  async function poll() {
    if (pollPromise) return pollPromise;
    if (!eligible() || !state.batch || state.busy) return;
    clearTimeout(pollTimer);
    const ticket = ++pollVersion,
      id = state.batch.batch_id;
    pollController = new AbortController();
    state.polling = true;
    const task = (async () => {
      try {
        const data = await api.batch(id, pollController!.signal);
        if (ticket !== pollVersion || !eligible() || state.batch?.batch_id !== id) return;
        state.error = '';
        accept(data);
      } catch (cause) {
        if (ticket === pollVersion && !isAbort(cause))
          state.error = `暂时无法读取原批次：${message(cause)}。请重开此窗口恢复查看。`;
      } finally {
        if (ticket === pollVersion) {
          state.polling = false;
          pollPromise = null;
          schedulePoll();
        }
      }
    })();
    pollPromise = task;
    await task;
  }

  function storageChanged(event: StorageEvent) {
    if (event.key !== BUTLER_IMPORT_STORAGE_KEY || !event.newValue || !state.batch) return;
    try {
      const saved = JSON.parse(event.newValue);
      if (saved.batch_id !== state.batch.batch_id || saved.batch_status !== 'cancelled') return;
      stopPolling();
      state.resumePending = null;
      state.batch = { ...state.batch, status: 'cancelled', can_retry: false, can_cancel: false };
    } catch {
      /* invalid cross-tab data has no effect */
    }
  }

  return {
    stopPolling,
    resetRefreshState,
    schedulePoll,
    accept,
    poll,
    storageChanged,
  };
}
