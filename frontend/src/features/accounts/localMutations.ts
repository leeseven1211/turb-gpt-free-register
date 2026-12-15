import type { AccountActionContext } from './useAccounts';
import { confirmDialog, promptDialog } from '../../shared/dialogService';
import { BulkMutationPendingError, projectBulkMutation, submitBulkMutation } from '../../api/bulkMutations';
import { parseAccountResponseRecord, splitActionDescriptor } from './accountActionShared';
import {
  initialMutationErrorPrefix,
  isLocalMutationSupported,
  keyForLocalMutation,
  localMutationErrorMessage,
  localMutationIdsFrom,
  type LocalAccountMutationDependencies,
} from './localMutationSupport';
import {
  executeArchiveOrDeleteMutation,
  executeDeleteDeactivatedMutation,
  executeEmailInvalidMutation,
  executeRestoreAccountMutation,
  type LocalMutationAttemptState,
} from './localMutationHandlers';

export type { LocalAccountMutationDependencies } from './localMutationSupport';

/** Local mutation semantics, isolated from the list DOM and mutable legacy selection. */
export function createLocalAccountMutations(deps: LocalAccountMutationDependencies) {
  const resolvedDeps: LocalAccountMutationDependencies = {
    ...deps,
    confirm: deps.confirm ?? confirmDialog,
    prompt: deps.prompt ?? promptDialog,
  };
  const pending = new Set<string>();

  async function post(path: string, body: object, timeout = false) {
    if (
      [
        '/api/accounts/archive-bulk',
        '/api/accounts/delete-bulk',
        '/api/accounts/note-bulk',
        '/api/accounts/email-invalid-bulk',
      ].includes(path)
    ) {
      const result = await submitBulkMutation(deps.request, path, body, {
        onAccepted: (receipt) => deps.notify(`批量命令已受理，正在执行（命令 ${receipt.command_id}）`),
      });
      return parseAccountResponseRecord(
        projectBulkMutation(result, 'accounts', path.endsWith('/delete-bulk') ? 'delete' : 'update'),
      );
    }
    const controller = timeout ? new AbortController() : undefined;
    const timer = controller ? setTimeout(() => controller.abort(), 30000) : undefined;
    try {
      return parseAccountResponseRecord(
        await deps.request(path, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
          ...(controller ? { signal: controller.signal } : {}),
        }),
      );
    } finally {
      if (timer !== undefined) clearTimeout(timer);
    }
  }

  async function refresh(context: AccountActionContext, summary: boolean, accepted: boolean) {
    const results = await Promise.allSettled([
      Promise.resolve().then(() => deps.refresh(context)),
      ...(summary ? [Promise.resolve().then(() => deps.refreshSummary())] : []),
    ]);
    const failure = results.find((result): result is PromiseRejectedResult => result.status === 'rejected');
    if (failure)
      deps.notify(
        `${accepted ? '操作已处理，' : ''}页面刷新失败: ${localMutationErrorMessage(failure.reason)}`,
      );
  }

  async function invoke(
    descriptor: string,
    context: AccountActionContext,
    trigger: HTMLElement | null = null,
  ): Promise<void> {
    if (!isLocalMutationSupported(descriptor))
      throw new Error(`未支持的账号动作：${splitActionDescriptor(descriptor).name}`);
    if (deps.canInvoke?.(descriptor, trigger) === false) return;
    const { name, value, hasValue } = splitActionDescriptor(descriptor),
      wholeScope = name === 'deleteDeactivatedAccounts',
      emailInvalid = name === 'account-email-invalid' || name === 'setAccountsEmailInvalid';
    let key: string | undefined;
    const state: LocalMutationAttemptState = {
      prefix: initialMutationErrorPrefix(name, wholeScope, emailInvalid),
      restore: undefined,
      attempted: false,
      accepted: false,
      refreshSummary: false,
    };
    try {
      const ids = wholeScope ? [] : localMutationIdsFrom(context);
      if (!wholeScope && !ids.length) {
        deps.notify('请先选择账号');
        return;
      }
      if (name.startsWith('account-') && ids.length !== 1) throw new Error('此操作只能选择一个账号');
      key = keyForLocalMutation(descriptor, context);
      if (pending.has(key)) {
        key = undefined;
        return;
      }
      pending.add(key);
      const id = ids[0],
        row = wholeScope ? undefined : context.rowHints.find((item) => String(item.id) === String(id));
      const email = wholeScope ? '' : context.expectedEmails[String(id)] || row?.email || '';
      const env = {
        deps: resolvedDeps,
        post,
        descriptor,
        name,
        value: hasValue ? value : undefined,
        context,
        trigger,
        ids,
        id,
        row,
        email,
        state,
      };
      if (emailInvalid) await executeEmailInvalidMutation(env);
      else if (wholeScope) await executeDeleteDeactivatedMutation(env);
      else if (name === 'account-restore') await executeRestoreAccountMutation(env);
      else await executeArchiveOrDeleteMutation(env);
    } catch (error) {
      deps.notify(
        error instanceof BulkMutationPendingError
          ? error.message
          : `${state.accepted ? '操作已处理，页面更新失败: ' : state.prefix}${localMutationErrorMessage(error)}`,
      );
    } finally {
      if (state.accepted || (wholeScope && state.attempted))
        await refresh(context, state.refreshSummary || wholeScope, state.accepted);
      try {
        if (state.attempted) deps.selectionChanged?.(context);
      } finally {
        try {
          state.restore?.();
        } finally {
          if (key) pending.delete(key);
        }
      }
    }
  }

  return {
    isSupported: isLocalMutationSupported,
    invoke,
    isPending: (descriptor: string, context: AccountActionContext) =>
      pending.has(keyForLocalMutation(descriptor, context)),
  };
}
