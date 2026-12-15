import type { ComputedRef, Ref } from 'vue';
import { isAbort } from '../../api/client';
import { taskId } from '../../api/taskIds';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import type { RegistrationApi, RegistrationId } from '../../api/registration';
import type { RegistrationDeps } from './contracts';
import { emptyDetail, message, terminalStatuses, type RegistrationOwnerState } from './registrationState';

interface RegistrationDetailContext {
  api: RegistrationApi;
  deps: RegistrationDeps;
  state: RegistrationOwnerState;
  docVisible: ComputedRef<boolean> | Ref<boolean>;
  isDisposed(): boolean;
}

export function useRegistrationDetail({
  api,
  deps,
  state,
  docVisible,
  isDisposed,
}: RegistrationDetailContext) {
  const detailRequest = useAbortableRequest();
  const compareRequest = useAbortableRequest();
  let detailTimer: number | undefined;
  let detailLoaded = false;
  const detailActive = () => !isDisposed() && docVisible.value && state.detail.id !== null;
  const detailValid = (id: RegistrationId, isCurrent: () => boolean) =>
    detailActive() && isCurrent() && String(state.detail.id) === String(id);

  function invalidateDetail() {
    detailRequest.cancel();
    compareRequest.cancel();
    window.clearTimeout(detailTimer);
    detailTimer = undefined;
    state.detail.loading = false;
    state.detail.comparing = false;
  }
  async function refreshDetail(silent = detailLoaded, resetError = false) {
    if (!detailActive()) return;
    window.clearTimeout(detailTimer);
    const id = state.detail.id!,
      req = detailRequest.start();
    if (!silent) state.detail.loading = true;
    if (resetError) state.detail.error = '';
    const valid = () => detailValid(id, req.isCurrent);
    try {
      const result = await api.log(id, req.signal);
      if (!valid()) return;
      state.detail.job = result.job || null;
      state.detail.log = String(result.log || '');
      const debug = await api.debug(id, req.signal);
      if (!valid()) return;
      state.detail.debug = debug?.enabled ? debug : null;
      if (!debug?.enabled) {
        const diagnostics = await api.diagnostics(id, req.signal);
        if (!valid()) return;
        state.detail.diagnostics = diagnostics;
      } else state.detail.diagnostics = null;
      detailLoaded = true;
      state.detail.error = '';
    } catch (error) {
      if (valid() && !isAbort(error)) state.detail.error = message(error);
    } finally {
      req.finish();
      if (valid()) {
        state.detail.loading = false;
        if (!terminalStatuses.includes(String(state.detail.job?.status || '')))
          detailTimer = window.setTimeout(() => void refreshDetail(), 2000);
      }
    }
  }
  function openLog(id: RegistrationId, stepId?: string | null) {
    const exact = taskId(id),
      job = state.batch?.items?.find((row) => String(row.id) === String(exact));
    if (job?.operation_task_id && deps.openTask) {
      deps.openTask(job.operation_task_id, job.operation_run_id || null, stepId || null);
      return;
    }
    invalidateDetail();
    detailLoaded = false;
    state.detail = { ...emptyDetail(), id: exact };
    void refreshDetail(false, true);
  }
  function closeDetail() {
    invalidateDetail();
    detailLoaded = false;
    state.detail = emptyDetail();
  }
  async function compare(id: RegistrationId) {
    const exact = taskId(id);
    if (!detailActive() || String(state.detail.id) !== String(exact)) return null;
    const req = compareRequest.start();
    const valid = () => detailValid(exact, req.isCurrent);
    state.detail.comparing = true;
    state.detail.compareError = '';
    try {
      const value = await api.compare(exact, req.signal);
      if (!valid()) return null;
      state.detail.comparison = value;
      return value;
    } catch (error) {
      if (valid() && !isAbort(error)) {
        state.detail.compareError = message(error);
        throw error;
      }
      return null;
    } finally {
      req.finish();
      if (valid()) state.detail.comparing = false;
    }
  }
  return { invalidateDetail, refreshDetail, openLog, closeDetail, compare };
}
