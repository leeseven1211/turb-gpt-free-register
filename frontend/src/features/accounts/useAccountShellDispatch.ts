import type { Ref } from 'vue';
import { request as clientRequest } from '../../api/client';
import type { AccountActionDispatcher } from './actions';
import type C2aReimport from './C2aReimport.vue';
import type EmailChange from './EmailChange.vue';
import type { AccountsCallbacks } from './presentation';
import type { AccountQuerySpec } from './queryAdapter';
import { addSelectedAccountsToSales } from './salesActions';
import type { AccountActionContext } from './useAccounts';

export interface AccountShellDispatchOptions {
  actions: AccountActionDispatcher;
  callbacks: AccountsCallbacks;
  request?: (path: string, options?: RequestInit) => Promise<unknown>;
  teamJoin: (context: AccountActionContext) => void | Promise<unknown>;
  removeAcknowledgedSelection: (ids: string[]) => void;
  emailChange: Ref<InstanceType<typeof EmailChange> | undefined>;
  c2a: Ref<InstanceType<typeof C2aReimport> | undefined>;
  onOpenSales?: () => void | Promise<unknown>;
  onOpenBulkFromAccounts?: (
    selected: boolean,
    payload: { ids: readonly string[]; query: AccountQuerySpec },
  ) => void | Promise<unknown>;
  onOpenTaskHistory?: (email: string) => void | Promise<unknown>;
}

/** 路由账号工具栏与行菜单动作到领域执行器或宿主跨页回调。 */
export function createAccountShellDispatch(options: AccountShellDispatchOptions) {
  return function dispatch(action: string, context: AccountActionContext, trigger: HTMLElement | null) {
    if (options.actions.isSupported(action)) return options.actions.invoke(action, context, trigger);
    switch (action) {
      case 'account-join-team':
      case 'joinSelectedAccountsToTeam':
        return options.teamJoin(context);
      case 'addSelectedAccountsToSales':
        return addSelectedAccountsToSales(context, {
          request: options.request ?? clientRequest,
          notify: (message) => options.callbacks.notify?.(message),
          removeAcknowledgedSelection: (ids) => options.removeAcknowledgedSelection([...ids]),
          openSales: options.onOpenSales,
        });
      case 'bulk-from-account-filters':
      case 'bulk-from-selected-accounts':
        return options.onOpenBulkFromAccounts?.(action === 'bulk-from-selected-accounts', {
          ids: [...context.accountIds],
          query: context.querySnapshot,
        });
      case 'account-task-history': {
        const id = context.accountIds[0];
        if (!id) {
          options.callbacks.notify?.('请先选择账号');
          return;
        }
        return options.onOpenTaskHistory?.(context.expectedEmails[id] || '');
      }
      case 'reimportSelectedC2a':
        return options.c2a.value?.open(context, trigger);
      case 'openBulkEmailChangeForSelectedAccounts':
        return options.emailChange.value?.openBulk(context, trigger);
      case 'account-email-change': {
        const id = context.accountIds[0];
        if (!id) {
          options.callbacks.notify?.('请先选择账号');
          return;
        }
        return options.emailChange.value?.openSingle(id, context, trigger);
      }
      default:
        return options.callbacks.invoke(action, context, trigger);
    }
  };
}
