import {
  computed,
  effectScope,
  getCurrentInstance,
  getCurrentScope,
  onBeforeUnmount,
  onScopeDispose,
  reactive,
  ref,
  watch,
} from 'vue';
import { isAbort } from '../../api/client';
import { notifyToast, type ToastOptions } from '../../shared/toast';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import { createRegistrationApi, type RegistrationSummary } from '../../api/registration';
import type { RegistrationDeps } from './contracts';
import {
  emptyDetail,
  message,
  type RegistrationOwnerState,
  type RegistrationMutationState,
} from './registrationState';
import { useRegistrationBatch } from './useRegistrationBatch';
import { useRegistrationDetail } from './useRegistrationDetail';
import { createRegistrationActions } from './registrationActions';

const metadataCacheMs = 10000;

export function useRegistration(deps: RegistrationDeps) {
  const outerInstance = getCurrentInstance();
  const outerScope = getCurrentScope();
  const scope = effectScope();

  const owner = scope.run(() => {
    const api = deps.api || createRegistrationApi();
    const visible = ref(Boolean(deps.visible));
    const disposed = ref(false);
    const docVisible = useVisibilityGate(() => true);
    const active = computed(() => visible.value && docVisible.value && !disposed.value);
    const state = reactive<RegistrationOwnerState>({
      batch: null,
      batches: [],
      meta: null,
      summary: null,
      loading: false,
      error: '',
      batchId: '',
      batchRefreshGeneration: 0,
      statusCounts: {},
      creating: false,
      pendingActions: {},
      detail: emptyDetail(),
      metaError: '',
    });
    const registrationUnavailable = computed(() => {
      const feature = state.meta?.capabilities?.features?.register;
      if (state.metaError) return state.metaError;
      if (!state.meta) return state.metaError || '注册资格未确认，请刷新后重试';
      return feature?.enabled === true ? '' : String(feature?.reason || '注册资格未确认，请刷新后重试');
    });
    const notify = (text: string, options?: ToastOptions) => notifyToast(text, options, deps.notify);
    const summaryRequest = useAbortableRequest();
    const metaRequest = useAbortableRequest();
    let jobsTimer: number | undefined;
    let summaryTimer: number | undefined;
    let metaPromise: Promise<void> | undefined;
    let metaAt = 0;
    let metadataDirty = true;
    const mutations: RegistrationMutationState = { hold: 0, refreshPending: false };
    const batch = useRegistrationBatch({ api, state, active, mutations });
    const { invalidateJobs, load, setBatch, readBatchProgress } = batch;
    const detail = useRegistrationDetail({ api, deps, state, docVisible, isDisposed: () => disposed.value });
    const { invalidateDetail, refreshDetail, openLog, closeDetail, compare } = detail;

    function invalidatePageReads() {
      invalidateJobs();
      summaryRequest.cancel();
      metaRequest.cancel();
      metaPromise = undefined;
    }

    const { create, action, executeAction, batchActions } = createRegistrationActions({
      api,
      deps,
      state,
      registrationUnavailable,
      mutations,
      notify,
      invalidatePageReads,
      load,
      closeDetail,
      refreshDetail,
    });

    function clearPageTimers() {
      window.clearInterval(jobsTimer);
      window.clearInterval(summaryTimer);
      jobsTimer = summaryTimer = undefined;
    }
    function applySummary(value: RegistrationSummary) {
      state.summary = value;
    }
    function renderEmailSupply(value: RegistrationSummary['email_supply']) {
      state.summary = { ...(state.summary || {}), email_supply: value || {} };
    }
    function loadSummary(): Promise<void> {
      if (!active.value) return Promise.resolve();
      const req = summaryRequest.start();
      return (async () => {
        try {
          const result = await api.summary(req.signal);
          if (req.isCurrent() && active.value) applySummary(result);
        } catch (error) {
          if (req.isCurrent() && active.value && !isAbort(error))
            renderEmailSupply({ status: 'error', reason: '本地库存读取失败，请稍后重试' });
        } finally {
          req.finish();
        }
      })();
    }
    function ensureMeta(force = false): Promise<void> {
      if (metaRequest.active() && metaPromise) return metaPromise;
      if (force) metadataDirty = true;
      if (!active.value) return Promise.resolve();
      if (!metadataDirty && state.meta && Date.now() - metaAt < metadataCacheMs) return Promise.resolve();
      const req = metaRequest.start();
      const promise = (async () => {
        try {
          const value: any = await api.metadata(req.signal);
          if (!req.isCurrent() || !active.value) return;
          state.meta = { ...value, sources: Array.isArray(value.sources) ? value.sources : [] };
          state.metaError = '';
          metaAt = Date.now();
          metadataDirty = false;
        } catch (error) {
          if (req.isCurrent() && active.value && !isAbort(error)) {
            const detailText = message(error);
            state.metaError = /[\u3400-\u9fff]/.test(detailText)
              ? detailText
              : `邮箱来源读取失败，请稍后重试${detailText ? `（${detailText}）` : ''}`;
          }
        } finally {
          req.finish();
          if (req.isCurrent()) metaPromise = undefined;
        }
      })();
      metaPromise = promise;
      return promise;
    }
    function startPageReads(refreshMeta = false) {
      clearPageTimers();
      if (!active.value) return;
      void ensureMeta(refreshMeta);
      void load({ coalesce: true }, true);
      void loadSummary();
      jobsTimer = window.setInterval(() => {
        void load({ automatic: true });
      }, 5000);
      summaryTimer = window.setInterval(() => {
        if (!summaryRequest.active()) void loadSummary();
        void ensureMeta(true);
      }, 10000);
    }
    function setVisible(value: boolean) {
      if (visible.value === value) return;
      visible.value = value;
      if (!value) {
        clearPageTimers();
        invalidatePageReads();
      } else startPageReads(true);
    }

    watch(
      docVisible,
      (isDocVisible) => {
        if (disposed.value) return;
        if (!isDocVisible) {
          clearPageTimers();
          invalidatePageReads();
          invalidateDetail();
        } else {
          startPageReads(true);
          if (state.detail.id !== null) void refreshDetail();
        }
      },
      { flush: 'sync' },
    );

    function dispose() {
      if (disposed.value) return;
      disposed.value = true;
      clearPageTimers();
      invalidatePageReads();
      invalidateDetail();
      scope.stop();
    }

    return {
      state,
      active,
      registrationUnavailable,
      ensureMeta,
      load,
      loadSummary,
      renderEmailSupply,
      applySummary,
      setVisible,
      setBatch,
      create,
      action,
      executeAction,
      compare,
      openLog,
      closeDetail,
      notify,
      batchActions,
      readBatchProgress,
      dispose,
    };
  })!;

  if (outerInstance) onBeforeUnmount(owner.dispose);
  else if (outerScope) onScopeDispose(owner.dispose);

  return owner;
}
