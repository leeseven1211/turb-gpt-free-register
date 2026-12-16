import { copyText } from '../shared/clipboard';
import { notifyToast, type NotifyFn } from '../shared/toast';
import { accountQuery } from '../features/accounts/accountQuery';
import type { AccountToolbarCapabilities } from '../features/accounts/accountToolbar';
import type { AccountConfigField } from '../features/accounts/accountFilterLabels';
import type { AccountActionContext } from '../features/accounts/useAccounts';
import type { RegistrationRetryEntry, RegistrationRetryReceipt } from '../features/accounts/setupActions';
import type { TaskFilters, TaskId } from '../api/tasks';
import type { AccountsDomainHandle } from './domainContracts';

let fallbackModalScrollY = 0;

export function syncModalScrollLock(): void {
  if (typeof document === 'undefined') return;
  const open = ['liveLogPanel', 'accountDetailDrawer', 'emailChangeModal'].some((id) => {
    const panel = document.getElementById(id);
    return panel && !panel.closest('.hidden,[hidden]');
  });
  const locked = document.body.classList.contains('modal-open');
  if (open && !locked) {
    fallbackModalScrollY = window.scrollY || document.documentElement.scrollTop || 0;
    document.body.style.top = `-${fallbackModalScrollY}px`;
    document.body.classList.add('modal-open');
    document.documentElement.style.overflow = 'hidden';
  } else if (!open && locked) {
    document.body.classList.remove('modal-open');
    document.body.style.top = '';
    document.documentElement.style.overflow = '';
    window.scrollTo(0, fallbackModalScrollY);
  }
}

export interface AccountMountBridgeState {
  instance?: Pick<AccountsDomainHandle, 'syncToolbarPending' | 'setToolbarBusyLabel' | 'clearSelection'> &
    Partial<Pick<AccountsDomainHandle, 'pollStatuses' | 'showRegistrationResult'>>;
  visible?: boolean;
  capabilities?: AccountToolbarCapabilities;
  notify?: NotifyFn;
  owner?: () => {
    showRegistrationResult: (
      result: Partial<RegistrationRetryReceipt>,
      context: AccountActionContext | null,
      open: (items: readonly RegistrationRetryEntry[]) => void | Promise<void>,
    ) => void;
  };
  refresh?: () => Promise<void>;
  actionButton: (action: string, trigger?: HTMLElement | null) => HTMLElement | null;
  getConfigFields?: () => readonly AccountConfigField[];
  getOperationWorkers?: () => number;
  getLiveCheckDriver?: () => string | null;
  readConfigCached?: () => Promise<readonly AccountConfigField[]>;
  openJoinFromAccounts?: (payload: Record<string, unknown>) => void | Promise<unknown>;
  navigateTeams?: (nav: Record<string, unknown>) => void | Promise<unknown>;
  openSales?: () => void | Promise<unknown>;
  openBulkFromAccounts?: (
    selected: boolean,
    payload: { ids: readonly string[]; query: Record<string, unknown> },
  ) => void | Promise<unknown>;
  openTasks?: (options: {
    filters?: Partial<TaskFilters>;
    taskId?: TaskId;
    runId?: TaskId | null;
  }) => void | Promise<unknown>;
  openTask?: (id: string | number, runId?: string | number | null) => void | Promise<unknown>;
  openLog?: (id: string | number) => void | Promise<unknown>;
  reloadCodex?: () => void | Promise<unknown>;
  refreshSummary?: () => void | Promise<unknown>;
}

export function createAccountMountDependencies(bridgeState: AccountMountBridgeState) {
  const notify: NotifyFn = bridgeState.notify ?? ((message, options) => notifyToast(message, options));
  const selectionChanged = () => bridgeState.instance?.syncToolbarPending();
  const pollStatuses = () => bridgeState.instance?.pollStatuses?.() ?? Promise.resolve(false);
  const refresh = () => bridgeState.refresh?.() ?? Promise.resolve();
  const { actionButton } = bridgeState;

  function beginBusy(action: string, trigger?: HTMLElement | null, label?: string) {
    const button = actionButton(action, trigger);
    if (action === 'account-copy-secret:account_password' && button?.closest('.ac-password-cell')) {
      return undefined;
    }
    const old = button?.textContent;
    const managed = Boolean(button?.closest?.('#accountsToolbarV2'));
    if (managed) bridgeState.instance?.setToolbarBusyLabel(action, label);
    else if (button instanceof HTMLButtonElement) {
      button.disabled = true;
      if (label) button.textContent = label;
    }
    return () => {
      if (managed) bridgeState.instance?.setToolbarBusyLabel(action);
      else if (button instanceof HTMLButtonElement) {
        if (old != null) button.textContent = old;
        button.disabled = false;
      }
      selectionChanged();
    };
  }

  return {
    query: accountQuery,
    capabilities: bridgeState.capabilities ?? {},
    syncModalScrollLock,
    getConfigFields: () => bridgeState.getConfigFields?.() ?? [],
    teamBridge: {
      openJoinFromAccounts: (payload: Record<string, unknown>) => bridgeState.openJoinFromAccounts?.(payload),
      navigate: (nav: Record<string, unknown>) => bridgeState.navigateTeams?.(nav),
    },
    onOpenSales: () => bridgeState.openSales?.(),
    onOpenBulkFromAccounts: (
      selected: boolean,
      payload: { ids: readonly string[]; query: Record<string, unknown> },
    ) => bridgeState.openBulkFromAccounts?.(selected, payload),
    onOpenTaskHistory: (email: string) => bridgeState.openTasks?.({ filters: { target: email } }),
    emailChangeDependencies: {
      notify,
      refreshAccounts: refresh,
      openTasks: (options: { filters?: Partial<TaskFilters>; taskId?: TaskId; runId?: TaskId | null }) =>
        bridgeState.openTasks?.(options),
      openTask: (id: string | number, runId?: string | number | null) => bridgeState.openTask?.(id, runId),
      syncModalScrollLock,
      fallbackFocus: () => actionButton('openBulkEmailChangeForSelectedAccounts') as HTMLButtonElement | null,
    },
    c2aDependencies: {
      notify,
      refreshAccounts: refresh,
      selectionChanged,
      openTasks: (options: { filters?: Partial<TaskFilters>; taskId?: TaskId; runId?: TaskId | null }) =>
        bridgeState.openTasks?.(options),
      beginBusy: (trigger?: HTMLElement | null, label?: string) =>
        beginBusy('reimportSelectedC2a', trigger, label),
    },
    actionDependencies: {
      notify,
      clipboard: (text: string, feedback = true) => copyText(text, feedback, notify),
      reloadCodex: () => bridgeState.reloadCodex?.(),
      setup: {
        refresh,
        pollStatuses,
        operationWorkers: () => bridgeState.getOperationWorkers?.() ?? 3,
        openTasks: (options: { filters?: Partial<TaskFilters>; taskId?: TaskId; runId?: TaskId | null }) =>
          bridgeState.openTasks?.(options),
        openLog: (id: string | number) => bridgeState.openLog?.(id),
        openTask: (id: string | number, runId?: string | number | null) => bridgeState.openTask?.(id, runId),
        showRegistrationResult: (
          result: Partial<RegistrationRetryReceipt>,
          context: AccountActionContext | null,
          open: (items: readonly RegistrationRetryEntry[]) => void | Promise<void>,
        ) => bridgeState.owner?.().showRegistrationResult(result, context, open),
      },
      local: {
        refresh,
        refreshSummary: () => bridgeState.refreshSummary?.(),
        clearSelection: () => bridgeState.instance?.clearSelection(),
        selectionChanged,
      },
      queued: {
        refresh,
        pollStatuses,
        refreshSummary: () => bridgeState.refreshSummary?.(),
        operationWorkers: () => bridgeState.getOperationWorkers?.() ?? 3,
        configuredLiveCheckDriver: () => bridgeState.getLiveCheckDriver?.() ?? null,
        readConfig: () => bridgeState.readConfigCached?.() ?? Promise.resolve([]),
        fallbackConfig: () => bridgeState.getConfigFields?.() ?? [],
        openAccountTaskLog: (id: string | number, runId?: string | number | null) =>
          bridgeState.openTask?.(id, runId),
        openTasks: (options: { filters?: Partial<TaskFilters>; taskId?: TaskId; runId?: TaskId | null }) =>
          bridgeState.openTasks?.(options),
        openReceiptTask: (taskId: string | number, runId?: string | number | null) =>
          bridgeState.openTasks?.({ taskId, runId }),
        isOwnerActive: () => Boolean(bridgeState.visible) && !document.hidden,
        updateBusyLabel: (action: string, trigger?: HTMLElement | null, label = '') => {
          const button = actionButton(action, trigger);
          if (button?.closest?.('#accountsToolbarV2')) {
            bridgeState.instance?.setToolbarBusyLabel(action, label);
          } else if (button && label) {
            button.textContent = label;
          }
        },
      },
      canInvoke: (action: string, trigger?: HTMLElement | null) => {
        const button = actionButton(action, trigger);
        const disabled = button instanceof HTMLButtonElement ? button.disabled : false;
        return (
          !button ||
          (!disabled &&
            button.getAttribute('aria-disabled') !== 'true' &&
            !button.classList.contains('feature-unavailable'))
        );
      },
      beginBusy,
    },
    callbacks: {
      notify,
      invoke: () => {},
      onStateChange: selectionChanged,
    },
  };
}
