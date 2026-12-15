import type { AccountActionContext } from './useAccounts';
import type { AccountActionDependencies } from './actions';
import { confirmDialog } from '../../shared/dialogService';
import { accountTaskReference, openAccountOperationTasks } from './taskNavigation';
import { taskId } from '../../api/taskIds';
import {
  actionErrorMessage,
  ownProperty,
  parseAccountResponseRecord,
  splitActionDescriptor,
} from './accountActionShared';
import {
  bulkSetupActions,
  isRetrySetupAction,
  isSingleSetupAction,
  isSupportedSetupAction,
  setupAccountActions,
  setupConfirmationMessage,
  setupErrorPrefix,
  type AccountSetupDependencies,
  type RegistrationRetryEntry,
  type SetupAccountAction,
} from './setupActionContracts';
import {
  executeAccountSetupAction,
  executeCodexSetupAction,
  executeRegistrationRetrySetupAction,
  executeUploadSub2SetupAction,
} from './setupActionHandlers';
import { hasAcceptedSetupResult, snapshotSetupContext } from './setupActionReceipts';

export type {
  AccountSetupDependencies,
  AccountTaskOpen,
  RegistrationRetryEntry,
  RegistrationRetryReceipt,
} from './setupActionContracts';

export function createAccountSetupActions(base: AccountActionDependencies, deps: AccountSetupDependencies) {
  const confirmAction = base.confirm ?? confirmDialog;
  const pending = new Set<string>(),
    retryPending = new Set<string>();
  const keyFor = (descriptor: string, ids: readonly string[]) =>
    isSingleSetupAction(splitActionDescriptor(descriptor).name)
      ? JSON.stringify([descriptor, ...ids])
      : descriptor;

  async function openRegistrationTasks(
    items: readonly RegistrationRetryEntry[],
    context: AccountActionContext,
  ): Promise<void> {
    const item = items.length === 1 ? items[0] : undefined;
    const row = item && context.rowHints.find((value) => String(value.id) === String(item.account_id));
    const reference = accountTaskReference(item);
    await deps.openTasks({
      filters: {
        target:
          item?.email ||
          row?.email ||
          (item ? context.expectedEmails[String(item.account_id)] || String(item.account_id ?? '') : '') ||
          '',
      },
      taskId: reference?.taskId,
      runId: reference?.runId ?? null,
    });
    if (!reference && item?.job_id) await deps.openLog(taskId(item.job_id));
  }

  async function pageUpdate(update: () => Promise<unknown>): Promise<void> {
    try {
      await update();
    } catch (cause) {
      base.notify(`请求已处理，但页面更新失败: ${actionErrorMessage(cause)}`);
    }
  }

  function refreshAndOpen(
    context: AccountActionContext,
    options?: { single: boolean; type: string; target?: string; result?: unknown },
  ): void {
    if (
      options &&
      hasAcceptedSetupResult(
        options.result,
        options.type === 'sub2api_manual_upload' ? ['queued'] : undefined,
        options.single,
      )
    ) {
      void pageUpdate(() => openAccountOperationTasks(deps, options));
    }
    void pageUpdate(() => deps.refresh(context));
  }

  async function invoke(
    descriptor: string,
    supplied: AccountActionContext,
    trigger: HTMLElement | null = null,
  ): Promise<void> {
    if (!isSupportedSetupAction(descriptor))
      throw new Error(`未支持的账号动作：${splitActionDescriptor(descriptor).name}`);
    if (base.canInvoke?.(descriptor, trigger) === false) return;
    const { name, value } = splitActionDescriptor(descriptor);
    const action =
      name === 'account-action'
        ? (value as SetupAccountAction)
        : ownProperty(bulkSetupActions, name)
          ? bulkSetupActions[name]
          : undefined;
    const details = action ? setupAccountActions[action] : undefined;
    let key: string | undefined,
      restore: (() => void) | undefined,
      retryIds: readonly string[] = [],
      submissionConfirmed = false;
    let errorPrefix = setupErrorPrefix(name, details);
    try {
      const context = snapshotSetupContext(supplied),
        ids = context.accountIds.map(Number),
        id = ids[0];
      if (!ids.length) {
        base.notify('请先选择账号');
        return;
      }
      if (isSingleSetupAction(name) && ids.length !== 1) throw new Error('此操作只能选择一个账号');
      const row = context.rowHints.find((item) => String(item.id) === String(id));
      const email = context.expectedEmails[String(id)] || row?.email || '';
      const labelEmail = row?.email || email || `账号 #${id}`;
      if (name === 'account-registration-task') {
        await openRegistrationTasks([{ account_id: id, email, job_id: taskId(value) }], context);
        return;
      }
      if (isRetrySetupAction(name) && context.accountIds.some((itemId) => retryPending.has(itemId))) {
        base.notify('所选账号的注册重跑正在提交，请稍后查看结果');
        return;
      }
      key = keyFor(descriptor, context.accountIds);
      if (pending.has(key)) {
        key = undefined;
        return;
      }
      pending.add(key);
      // Capture the account-level retry guard before an asynchronous confirmation opens a duplicate path.
      if (isRetrySetupAction(name)) {
        retryIds = context.accountIds;
        retryIds.forEach((itemId) => retryPending.add(itemId));
      }
      const confirmation = setupConfirmationMessage({
        name,
        details,
        ids,
        id,
        email,
        labelEmail,
        retryLabel: row?.registration_retry?.label,
        operationWorkers: deps.operationWorkers(),
      });
      if (!(await confirmAction(confirmation))) return;
      restore =
        base.beginBusy?.(
          descriptor,
          trigger,
          isRetrySetupAction(name) ? '提交中…' : name === 'uploadSelectedCodexSub2' ? '提交上传…' : undefined,
        ) || undefined;
      const post = async (path: string, body: object) => {
        const result = parseAccountResponseRecord(
          await base.request(path, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
          }),
          true,
        );
        submissionConfirmed = true;
        return result;
      };
      const env = { base, deps, post, pageUpdate, refreshAndOpen, openRegistrationTasks };
      if (action && details) {
        await executeAccountSetupAction(env, { name, action, details, ids, id, labelEmail, context });
      } else if (name.startsWith('codex-') || name === 'stopSelectedCodex' || name === 'retrySelectedCodex') {
        await executeCodexSetupAction(env, { name, ids, email, context });
      } else if (name === 'uploadSelectedCodexSub2') {
        await executeUploadSub2SetupAction(env, ids, context);
      } else if (isRetrySetupAction(name)) {
        await executeRegistrationRetrySetupAction(env, { name, ids, id, email, context });
      }
    } catch (cause) {
      if (submissionConfirmed)
        errorPrefix = isRetrySetupAction(name)
          ? '注册重跑请求已处理，页面更新失败: '
          : '请求已处理，但页面更新失败: ';
      base.notify(errorPrefix + actionErrorMessage(cause));
    } finally {
      if (key) pending.delete(key);
      retryIds.forEach((itemId) => retryPending.delete(itemId));
      restore?.();
    }
  }

  return {
    isSupported: isSupportedSetupAction,
    invoke,
    isPending: (descriptor: string, context: AccountActionContext) =>
      isRetrySetupAction(splitActionDescriptor(descriptor).name)
        ? context.accountIds.some((id) => retryPending.has(id))
        : pending.has(keyFor(descriptor, context.accountIds)),
  };
}
