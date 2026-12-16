import { computed, type ComputedRef } from 'vue';
import { taskId } from '../../api/taskIds';
import { confirmDialog } from '../../shared/dialogService';
import type { ToastOptions } from '../../shared/toast';
import type {
  RegistrationActionResponse,
  RegistrationApi,
  RegistrationCreateResponse,
  RegistrationId,
  RegistrationJob,
} from '../../api/registration';
import type { RegistrationAction, RegistrationDeps } from './contracts';
import {
  batchRetryStatuses,
  batchString,
  message,
  queuedStatuses,
  runningStatuses,
  type BatchAction,
  type RegistrationMutationState,
  type RegistrationOwnerState,
} from './registrationState';

interface RegistrationActionContext {
  api: RegistrationApi;
  deps: RegistrationDeps;
  state: RegistrationOwnerState;
  registrationUnavailable: ComputedRef<string>;
  mutations: RegistrationMutationState;
  notify(text: string, options?: ToastOptions): void;
  invalidatePageReads(): void;
  load(): Promise<void>;
  closeDetail(): void;
  refreshDetail(): Promise<void>;
}
const jobSegment = (id: RegistrationId) => encodeURIComponent(String(taskId(id)));

export function createRegistrationActions({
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
}: RegistrationActionContext) {
  let createFlight: Promise<RegistrationCreateResponse> | undefined;
  const actionFlights = new Map<string, Promise<RegistrationActionResponse>>();

  function mutationReceipt(
    value: RegistrationActionResponse | RegistrationCreateResponse,
    fallback = '已受理',
  ) {
    const detail =
      value.message ||
      value.warning ||
      (value.started_count != null
        ? `已提交 ${value.started_count} 个失败任务重跑`
        : value.deleted_count != null
          ? `已删除 ${value.deleted_count} 个任务`
          : value.cancelled != null
            ? `已取消 ${value.cancelled} 个排队任务`
            : fallback);
    const skipped = Array.isArray(value.skipped) ? value.skipped.length : 0;
    // 回执描述的是“提交/入队动作”，不是目标任务的历史失败状态。
    const tone: ToastOptions['tone'] = value.ok === false ? 'error' : skipped ? 'warning' : 'success';
    notify(String(detail) + (skipped ? `，跳过 ${skipped} 个` : ''), { tone });
  }
  function selectAcceptedBatch(receipt: {
    jobs?: readonly Pick<RegistrationJob, 'batch_id'>[];
    job?: Pick<RegistrationJob, 'batch_id'>;
    batch_id?: RegistrationId | null;
  }) {
    const id = batchString(receipt.jobs?.[0]?.batch_id || receipt.job?.batch_id || receipt.batch_id);
    if (id && id !== state.batchId) {
      state.batchId = id;
      state.batch = null;
    }
  }
  function action(path: string, payload: unknown = {}): Promise<RegistrationActionResponse> {
    const key = JSON.stringify([path, payload]);
    const current = actionFlights.get(key);
    if (current) return current;
    state.pendingActions[key] = true;
    mutations.hold += 1;
    invalidatePageReads();
    const promise = (async () => {
      try {
        const receipt = await api.action(path, payload);
        selectAcceptedBatch(receipt);
        mutations.refreshPending = true;
        mutationReceipt(receipt);
        if (/\/delete(?:-bulk)?$/.test(path) && state.detail.id !== null) {
          const deleted = Array.isArray(receipt.deleted)
            ? receipt.deleted
            : receipt.deleted === true
              ? [path.split('/').at(-2)]
              : [];
          if (deleted.some((id) => String(id) === String(state.detail.id))) closeDetail();
        }
        void load();
        if (state.detail.id !== null) void refreshDetail();
        return receipt;
      } catch (error) {
        notify(message(error), { tone: 'error' });
        throw error;
      } finally {
        mutations.hold -= 1;
        actionFlights.delete(key);
        delete state.pendingActions[key];
      }
    })();
    actionFlights.set(key, promise);
    return promise;
  }
  function create(payload: {
    count: number;
    workers: number;
    email_source: string;
    debug_enabled: boolean;
  }): Promise<RegistrationCreateResponse> {
    if (createFlight) return createFlight;
    if (registrationUnavailable.value) {
      const reason = registrationUnavailable.value;
      notify(reason);
      return Promise.reject(new Error(reason));
    }
    if (
      !Number.isSafeInteger(payload.count) ||
      payload.count < 1 ||
      !Number.isSafeInteger(payload.workers) ||
      payload.workers < 1
    ) {
      return Promise.reject(new Error('注册数量与并发线程数必须为有效的正整数'));
    }
    state.creating = true;
    createFlight = (async () => {
      try {
        const receipt = await api.create({ ...payload });
        selectAcceptedBatch(receipt);
        mutationReceipt(receipt, `已提交 ${receipt.submitted || 0} 个任务`);
        void load();
        return receipt;
      } catch (error) {
        notify(message(error), { tone: 'error' });
        throw error;
      } finally {
        state.creating = false;
        createFlight = undefined;
      }
    })();
    return createFlight;
  }
  function batchCandidates(kind: BatchAction) {
    const items = state.batch?.items || [];
    const statusOf = (row: RegistrationJob) => String(row.display_status || row.status || '');
    if (kind === 'stopBatch') return items.filter((row) => runningStatuses.includes(statusOf(row)));
    if (kind === 'cancelBatch') return items.filter((row) => queuedStatuses.includes(statusOf(row)));
    return items.filter((row) => {
      const rawStatus = String(row.status || '');
      if (rawStatus === 'cancelled' || rawStatus === 'stopped') return false;
      return batchRetryStatuses.includes(statusOf(row)) && row.retryable;
    });
  }
  const batchActions = computed(() => ({
    stopBatch: Boolean(state.batchId) && batchCandidates('stopBatch').length > 0,
    cancelBatch: Boolean(state.batchId) && batchCandidates('cancelBatch').length > 0,
    retryBatch: batchCandidates('retryBatch').length > 0,
  }));

  async function executeAction(
    kind: RegistrationAction,
    job?: RegistrationJob,
    selected: RegistrationId[] = [],
    debug = false,
  ) {
    const candidates =
      kind === 'stopBatch' || kind === 'cancelBatch' || kind === 'retryBatch' ? batchCandidates(kind) : [];
    const ids =
      kind === 'retryBulk' || kind === 'deleteBulk'
        ? selected.map((id) => taskId(id))
        : candidates.map((row) => taskId(row.id));
    if (['stopBatch', 'cancelBatch', 'retryBatch', 'retryBulk', 'deleteBulk'].includes(kind) && !ids.length) {
      notify('当前没有可操作的任务');
      return null;
    }
    if (['stopBatch', 'cancelBatch'].includes(kind) && !state.batchId) return null;
    if (kind === 'retry' && !job?.retryable) {
      notify('该任务当前不可重试');
      return null;
    }
    if (['stop', 'delete', 'retry'].includes(kind) && !job) throw new Error('任务不存在');
    const names: Record<RegistrationAction, string> = {
      cancelAll: '取消所有排队任务',
      stopBatch: `停止当前批次的 ${ids.length} 个运行中任务`,
      cancelBatch: `取消当前批次的 ${ids.length} 个排队任务`,
      retryBatch: `重跑当前批次的 ${ids.length} 个失败任务`,
      stop: `停止任务 #${job?.id}`,
      delete: `删除任务 #${job?.id} 与对应日志`,
      retry: `${job?.retry_label || '重试'}任务 #${job?.id}`,
      deleteBulk: `删除选中的 ${ids.length} 个任务与对应日志`,
      retryBulk: `重试选中的 ${ids.length} 个任务`,
    };
    const retryExplanation =
      kind === 'retry' && job?.retry_action === 'codex'
        ? '仅补跑 Codex 授权'
        : kind === 'retry' && job?.retry_action === 'twofa'
          ? '重新登录检查并补齐 Authenticator 2FA'
          : kind === 'retry' && job?.retry_action === 'registration_resume'
            ? '使用已保存账号密码继续邮箱验证'
            : '有原邮箱则复用，没有原邮箱则重新领取；已创建账号的任务按缺失步骤补跑，不能重试的由后端校验';
    const explain =
      kind === 'retry' || kind === 'retryBulk' || kind === 'retryBatch'
        ? `\n${retryExplanation}。原任务记录和日志会保留。`
        : kind === 'stop' || kind === 'stopBatch'
          ? '\n任务会在当前步骤检查点退出。'
          : kind === 'cancelAll' || kind === 'cancelBatch'
            ? '\n运行中的任务不受影响。'
            : '';
    const batch = encodeURIComponent(state.batchId);
    const jobId = job ? jobSegment(job.id) : '';
    const confirmAction = deps.confirm ?? confirmDialog;
    if (!(await confirmAction(`确定${names[kind]}吗？${explain}`))) return null;
    const routes: Record<RegistrationAction, [string, unknown]> = {
      cancelAll: ['/api/jobs/cancel-pending', {}],
      stopBatch: [`/api/jobs/batches/${batch}/stop`, {}],
      cancelBatch: [`/api/jobs/batches/${batch}/cancel`, {}],
      retryBatch: ['/api/jobs/retry-bulk', { job_ids: ids, debug_enabled: debug }],
      stop: [`/api/jobs/${jobId}/stop`, {}],
      delete: [`/api/jobs/${jobId}/delete`, {}],
      retry: [`/api/jobs/${jobId}/retry`, { debug_enabled: debug }],
      deleteBulk: ['/api/jobs/delete-bulk', { job_ids: ids }],
      retryBulk: ['/api/jobs/retry-bulk', { job_ids: ids, debug_enabled: debug }],
    };
    return action(...routes[kind]);
  }

  return { create, action, executeAction, batchActions };
}
