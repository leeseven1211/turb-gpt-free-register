import type { AccountActionDependencies } from './actions';
import { openAccountOperationTasks } from './taskNavigation';
import type { AccountActionContext } from './useAccounts';
import {
  isSingleSetupAction,
  type AccountSetupDependencies,
  type RegistrationRetryEntry,
} from './setupActionContracts';
import {
  acceptedRetryActions,
  actionTaskTypes,
  buildRetryReceipt,
  hasAcceptedSetupResult,
  retryReceiptSummary,
  setupCount,
  setupEntries,
  setupUnqueuedReasons,
} from './setupActionReceipts';

export interface SetupActionExecutionEnv {
  base: AccountActionDependencies;
  deps: AccountSetupDependencies;
  post: (path: string, body: object) => Promise<Record<string, unknown>>;
  pageUpdate: (update: () => Promise<unknown>) => Promise<void>;
  refreshAndOpen: (
    context: AccountActionContext,
    options?: { single: boolean; type: string; target?: string; result?: unknown },
  ) => void;
  openRegistrationTasks: (
    items: readonly RegistrationRetryEntry[],
    context: AccountActionContext,
  ) => Promise<void>;
}

export async function executeAccountSetupAction(
  env: SetupActionExecutionEnv,
  params: {
    name: string;
    action: string;
    details: { label: string; type: string };
    ids: number[];
    id: number | undefined;
    labelEmail: string;
    context: AccountActionContext;
  },
): Promise<void> {
  const { name, action, details, ids, id, labelEmail, context } = params;
  const single = name === 'account-action',
    result = await env.post(
      single ? `/api/accounts/${id}/action` : '/api/accounts/action-bulk',
      single ? { action } : { account_ids: ids, action },
    );
  const skipped = setupEntries(result.skipped).length;
  env.base.notify(
    single
      ? String(result.message || `${details.label}已入队`)
      : (skipped
          ? `已开始 ${setupCount(result.started_count)} 个，跳过 ${skipped} 个`
          : String(result.message || `${details.label}已入队`)) + setupUnqueuedReasons(result),
  );
  const type = actionTaskTypes(result, details.type, !single);
  env.refreshAndOpen(context, type ? { single, target: single ? labelEmail : '', type, result } : undefined);
}

export async function executeCodexSetupAction(
  env: SetupActionExecutionEnv,
  params: { name: string; ids: number[]; email: string; context: AccountActionContext },
): Promise<void> {
  const { name, ids, email, context } = params;
  if (name.startsWith('codex-')) {
    const endpoint = name === 'codex-stop' ? 'stop' : 'retry';
    const result = await env.post(`/api/codex/${endpoint}`, { email });
    env.base.notify(String(result.message || (name === 'codex-stop' ? '已发送停止信号' : '已开始补跑')));
    env.refreshAndOpen(
      context,
      name === 'codex-retry' ? { single: true, target: email, type: 'codex_retry', result } : undefined,
    );
    return;
  }
  const stop = name === 'stopSelectedCodex',
    result = await env.post(`/api/codex/${stop ? 'stop' : 'retry'}-bulk`, { account_ids: ids });
  const skipped = setupEntries(result.skipped).length;
  env.base.notify(
    stop
      ? `已停止 ${setupCount(result.stopped_count)} 个${skipped ? `，跳过 ${skipped} 个` : ''}`
      : (skipped
          ? `已开始 ${setupCount(result.started_count)} 个，跳过 ${skipped} 个`
          : String(result.message || '已开始批量补跑')) + setupUnqueuedReasons(result),
  );
  env.refreshAndOpen(context, stop ? undefined : { single: false, target: '', type: 'codex_retry', result });
}

export async function executeUploadSub2SetupAction(
  env: SetupActionExecutionEnv,
  ids: number[],
  context: AccountActionContext,
): Promise<void> {
  const result = await env.post('/api/accounts/codex/upload-sub2-bulk', { account_ids: ids }),
    skipped =
      setupCount(result.skipped_count ?? setupEntries(result.skipped).length) +
      setupCount(result.failed_count ?? setupEntries(result.failed).length);
  const reasons = skipped ? setupUnqueuedReasons(result) : '';
  if (result.accepted) {
    env.base.notify(
      `手动上传已入队 ${setupCount(result.queued_count ?? setupEntries(result.queued).length)} 个，未入队 ${skipped} 个，请在任务中心查看结果${reasons}`,
    );
    env.refreshAndOpen(context, { single: false, type: 'sub2api_manual_upload', result });
  } else {
    env.base.notify(
      `已上传 ${setupCount(result.uploaded_count)} 个${skipped ? `，跳过/失败 ${skipped} 个${reasons}` : ''}`,
    );
    await env.pageUpdate(() => env.deps.pollStatuses(context));
  }
}

export async function executeRegistrationRetrySetupAction(
  env: SetupActionExecutionEnv,
  params: {
    name: string;
    ids: number[];
    id: number | undefined;
    email: string;
    context: AccountActionContext;
  },
): Promise<void> {
  const { name, ids, id, email, context } = params;
  const result = await env.post(
    ids.length === 1 ? `/api/accounts/${id}/registration-retry` : '/api/accounts/registration-retry-bulk',
    ids.length === 1 ? {} : { account_ids: ids },
  );
  const receipt = buildRetryReceipt(result);
  const singleRegistration = isSingleSetupAction(name);
  env.base.notify(retryReceiptSummary(receipt) + (singleRegistration ? '' : setupUnqueuedReasons(result)));
  if (singleRegistration)
    env.deps.showRegistrationResult(receipt, context, (items) => env.openRegistrationTasks(items, context));
  if (singleRegistration) {
    const first = receipt.started[0] || receipt.reused[0];
    if (first && hasAcceptedSetupResult(receipt)) {
      const type = acceptedRetryActions(result)[0] || 'registration';
      await env.pageUpdate(() =>
        openAccountOperationTasks(env.deps, { single: true, target: email, type, result }),
      );
    }
  } else {
    const types = acceptedRetryActions(result);
    if (types.length && hasAcceptedSetupResult(receipt)) {
      await env.pageUpdate(() =>
        openAccountOperationTasks(env.deps, { single: false, type: types.join(','), result }),
      );
    } else if (hasAcceptedSetupResult(receipt)) {
      await env.pageUpdate(() =>
        openAccountOperationTasks(env.deps, { single: false, type: 'registration', result }),
      );
    }
  }
  await env.deps.refresh(context);
}
