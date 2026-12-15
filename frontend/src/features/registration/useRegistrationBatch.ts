import type { ComputedRef } from 'vue';
import { isAbort } from '../../api/client';
import { taskId } from '../../api/taskIds';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import type { RegistrationApi, RegistrationId } from '../../api/registration';
import type { RegistrationLoadOptions } from './contracts';
import {
  activeStatuses,
  batchString,
  message,
  type RegistrationMutationState,
  type RegistrationOwnerState,
} from './registrationState';

interface RegistrationBatchContext {
  api: RegistrationApi;
  state: RegistrationOwnerState;
  active: ComputedRef<boolean>;
  mutations: RegistrationMutationState;
}

export function useRegistrationBatch({ api, state, active, mutations }: RegistrationBatchContext) {
  const readRequest = useAbortableRequest();
  let refreshGeneration = 0;
  let loadedBatchId: string | undefined;
  let read: { batchId: string; promise: Promise<void> } | undefined;

  function invalidateJobs() {
    readRequest.cancel();
    read = undefined;
    state.loading = false;
  }
  function shouldPollJobs() {
    if (!active.value) return false;
    if (mutations.hold > 0) return false;
    const batch = state.batch;
    if (
      !batch ||
      String(batch.batch_id) !== state.batchId ||
      batch.projection_delayed ||
      mutations.refreshPending
    )
      return true;
    return (
      activeStatuses.some((status) => Number(batch.status_counts?.[status] || 0) > 0) ||
      batch.items.some((job) => activeStatuses.includes(String(job.status || '')))
    );
  }
  function load(options: RegistrationLoadOptions = {}, background = false): Promise<void> {
    if (options.progress_batch_id !== undefined) {
      const next = batchString(options.progress_batch_id);
      if (next !== state.batchId) {
        state.batchId = next;
        state.batch = null;
      }
    }
    if (!active.value || (options.automatic && !shouldPollJobs())) return Promise.resolve();
    const batchId = state.batchId;
    if ((options.automatic || options.coalesce) && readRequest.active() && read?.batchId === batchId)
      return read.promise;
    const req = readRequest.start();
    if (!options.automatic) refreshGeneration++;
    const generation = refreshGeneration;
    const silentRefresh = Boolean((options.automatic || background) && loadedBatchId === batchId);
    state.loading = !silentRefresh;
    if (!options.automatic && !background) state.error = '';
    const valid = () => active.value && req.isCurrent();
    const promise = (async () => {
      try {
        for (let correction = 0; correction < 2; correction++) {
          const result = await api.jobs(
            { batchId: state.batchId, refreshGeneration: generation },
            req.signal,
          );
          if (!valid()) return;
          if (Object.prototype.hasOwnProperty.call(result, 'status_counts'))
            state.statusCounts = result.status_counts || {};
          state.batches = result.progress_batches || [];
          const batch = result.progress_batch || null;
          if (!batch && state.batchId) {
            const fallback = batchString(state.batches[0]?.batch_id);
            if (fallback !== state.batchId) {
              state.batchId = fallback;
              state.batch = null;
              if (fallback && !correction) continue;
            }
          }
          if (!state.batchId && batch?.batch_id) state.batchId = batchString(batch.batch_id);
          state.batch = batch;
          state.batchRefreshGeneration = generation;
          state.error = '';
          mutations.refreshPending = false;
          loadedBatchId = state.batchId;
          return;
        }
      } catch (error) {
        if (valid() && !isAbort(error)) state.error = message(error);
      } finally {
        req.finish();
        if (req.isCurrent()) {
          state.loading = false;
          read = undefined;
        }
      }
    })();
    read = { batchId, promise };
    return promise;
  }
  function setBatch(id: string) {
    return load({ progress_batch_id: id });
  }
  function readBatchProgress(id: RegistrationId, signal: AbortSignal) {
    return api.progress(taskId(id), signal);
  }

  return { invalidateJobs, load, setBatch, readBatchProgress };
}
