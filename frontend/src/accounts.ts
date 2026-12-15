import { createApp } from 'vue';
import AccountsPageShell from './features/accounts/AccountsPageShell.vue';
import { copyAccountEmailKey } from './features/accounts/AccountEmailCopyButton.vue';
import { createAccountsApi } from './api/accounts';
import { createAccountDetailApi } from './api/accountDetail';
import type { AccountActionContext } from './features/accounts/useAccounts';
import { createAccountActions, type AccountActionDependencies } from './features/accounts/actions';
import { createAccountDownloads } from './features/accounts/browserDownloads';
import { request } from './api/client';
import type { AccountEmailChangeDependencies } from './features/accounts/useAccountEmailChange';
import type { C2aReimportDependencies } from './features/accounts/useC2aReimport';
import type { AccountToolbarCapabilities } from './features/accounts/accountToolbar';
import { createAccountQueryAdapter, type AccountQueryAdapter, type AccountQuerySpec } from './features/accounts/queryAdapter';
import type { AccountDetailPresentation } from './features/accounts/useAccountDetail';
import {
  createAccountPresentation,
  type AccountPresentation,
  type AccountsCallbacks,
} from './features/accounts/presentation';
import type { AccountTeamBridge } from './features/accounts/useAccountTeamCandidate';
import type { AccountConfigField } from './features/accounts/accountFilterLabels';

export { accountActionButton } from './features/accounts/accountToolbar';

export function mountAccounts(
  element: HTMLElement,
  options: {
    query: AccountQueryAdapter;
    presentation?: AccountPresentation;
    callbacks: AccountsCallbacks;
    detailPresentation?: AccountDetailPresentation;
    syncModalScrollLock: () => void;
    actionDependencies: Pick<
      AccountActionDependencies,
      | 'notify'
      | 'confirm'
      | 'clipboard'
      | 'reloadCodex'
      | 'canInvoke'
      | 'beginBusy'
      | 'queued'
      | 'setup'
    > & {
      local?: Omit<
        NonNullable<AccountActionDependencies['local']>,
        'removeAcknowledgedSelection'
      > & {
        removeAcknowledgedSelection?: (ids: readonly string[], context: AccountActionContext) => void;
      };
    };
    emailChangeDependencies: Omit<AccountEmailChangeDependencies, 'request'>;
    c2aDependencies: Omit<C2aReimportDependencies, 'request'>;
    capabilities: AccountToolbarCapabilities;
    teamBridge?: AccountTeamBridge;
    getConfigFields?: () => readonly AccountConfigField[];
    onOpenSales?: () => void | Promise<unknown>;
    onOpenBulkFromAccounts?: (
      selected: boolean,
      payload: { ids: readonly string[]; query: AccountQuerySpec },
    ) => void | Promise<unknown>;
    onOpenTaskHistory?: (email: string) => void | Promise<unknown>;
  },
) {
  const adapter = createAccountQueryAdapter(options.query);
  const downloads = createAccountDownloads({
    document,
    origin: window.location.origin,
    urls: URL,
    schedule: (callback, delay) => setTimeout(callback, delay),
  });
  const shellBridge: {
    openLiveLog?: (email: string) => void;
    removeAcknowledgedSelection?: (ids: string[]) => void;
  } = {};
  const actionDeps = options.actionDependencies;
  const actions = createAccountActions({
    ...actionDeps,
    queued: actionDeps.queued
      ? {
          ...actionDeps.queued,
          openLiveLog: actionDeps.queued.openLiveLog ?? ((email) => shellBridge.openLiveLog?.(email)),
        }
      : undefined,
    local: actionDeps.local
      ? {
          ...actionDeps.local,
          removeAcknowledgedSelection:
            actionDeps.local.removeAcknowledgedSelection ??
            ((ids) => shellBridge.removeAcknowledgedSelection?.([...ids])),
        }
      : undefined,
    request,
    ...downloads,
    now: () => new Date(),
    schedule: (callback, delay) => setTimeout(callback, delay),
  });
  const instance = createApp(AccountsPageShell, {
    adapter,
    api: createAccountsApi(adapter),
    presentation: options.presentation ?? createAccountPresentation({ getConfigFields: options.getConfigFields }),
    callbacks: options.callbacks,
    detailApi: createAccountDetailApi(),
    detailPresentation: options.detailPresentation,
    syncModalScrollLock: options.syncModalScrollLock,
    actions,
    emailChangeDependencies: { ...options.emailChangeDependencies, request },
    c2aDependencies: { ...options.c2aDependencies, request },
    initialCapabilities: options.capabilities,
    teamBridge: options.teamBridge,
    request,
    onOpenSales: options.onOpenSales,
    onOpenBulkFromAccounts: options.onOpenBulkFromAccounts,
    onOpenTaskHistory: options.onOpenTaskHistory,
  })
    .provide(copyAccountEmailKey, actionDeps.clipboard)
    .mount(element) as InstanceType<typeof AccountsPageShell>;
  shellBridge.openLiveLog = instance.openLiveLog;
  shellBridge.removeAcknowledgedSelection = instance.removeAcknowledgedSelection;
  return instance;
}
