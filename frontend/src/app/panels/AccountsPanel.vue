<script setup lang="ts">
import { provide } from 'vue';
import { createAccountsApi } from '../../api/accounts';
import { createAccountDetailApi } from '../../api/accountDetail';
import { request } from '../../api/client';
import { copyAccountEmailKey } from '../../features/accounts/AccountEmailCopyButton.vue';
import { createAccountActions } from '../../features/accounts/actions';
import { accountActionButton, type AccountToolbarCapabilities } from '../../features/accounts/accountToolbar';
import { createAccountDownloads } from '../../features/accounts/browserDownloads';
import { createAccountPresentation } from '../../features/accounts/presentation';
import { createAccountQueryAdapter } from '../../features/accounts/queryAdapter';
import { accountQuery } from '../../features/accounts/accountQuery';
import { copyText } from '../../shared/clipboard';
import { notifyToast } from '../../shared/toast';
import { createAccountMountDependencies } from '../accountsCoordinator';
import type { AppCoordinator } from '../appCoordinator';
import type { CapabilitiesStore } from '../capabilitiesStore';
import type { AccountsDomainHandle } from '../domainContracts';
import type { ConsoleNavigation } from '../navigation';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
  store: CapabilitiesStore;
  nav: ConsoleNavigation;
}>();

provide(copyAccountEmailKey, (text: string, feedback = true) => copyText(text, feedback));

const loadComponent = () => import('../../features/accounts/AccountsPageShell.vue');
let activeHandle: AccountsDomainHandle | null = null;

const adapter = createAccountQueryAdapter(accountQuery);
const downloads = createAccountDownloads({
  document,
  origin: window.location.origin,
  urls: URL,
  schedule: (cb, delay) => setTimeout(cb, delay),
});

const bridgeDeps = createAccountMountDependencies({
  get instance() {
    return activeHandle ?? undefined;
  },
  get visible() {
    return props.nav.activeTab.value === 'accounts' && props.nav.moduleViews.accounts !== 'sales';
  },
  capabilities: (props.store.capabilities.value.features || {}) as AccountToolbarCapabilities,
  notify: (message, options) => notifyToast(message, options),
  owner: () => {
    if (!activeHandle) throw new Error('账号列表正在加载，请稍后重试');
    return activeHandle;
  },
  refresh: () => (activeHandle ? activeHandle.refresh() : Promise.resolve()),
  actionButton: accountActionButton,
  getConfigFields: () => props.store.configFields.value,
  getOperationWorkers: () => props.store.getAccountOperationWorkers(),
  getLiveCheckDriver: () => props.store.getConfiguredLiveCheckDriver(),
  readConfigCached: () => props.store.readConfigCached(),
  openJoinFromAccounts: (payload) => props.coordinator.openJoinFromAccounts(payload),
  navigateTeams: (nav) => props.coordinator.navigateTeams(nav),
  openSales: () => props.coordinator.openSales(),
  openBulkFromAccounts: (selected, payload) => props.coordinator.openBulkFromAccounts(selected, payload),
  openTasks: (opts) => props.coordinator.openTasks(opts),
  openTask: (id, runId) => props.coordinator.openTaskDetail(id, runId ?? null),
  openLog: (id) => props.coordinator.openRegistrationLog(id),
  reloadCodex: () => props.coordinator.reloadCodex(),
  refreshSummary: () => props.coordinator.refreshSummary(),
});

const shellBridge: {
  openLiveLog?: (email: string) => void;
  removeAcknowledgedSelection?: (ids: string[]) => void;
} = {};
const actions = createAccountActions({
  ...bridgeDeps.actionDependencies,
  queued: {
    ...bridgeDeps.actionDependencies.queued,
    openLiveLog: (email: string) => shellBridge.openLiveLog?.(email),
  },
  local: {
    ...bridgeDeps.actionDependencies.local,
    removeAcknowledgedSelection: (ids) => shellBridge.removeAcknowledgedSelection?.([...ids]),
  },
  request,
  ...downloads,
  now: () => new Date(),
  schedule: (cb, delay) => setTimeout(cb, delay),
});

const domainProps = {
  adapter,
  api: createAccountsApi(adapter),
  presentation: createAccountPresentation({
    getConfigFields: () => props.store.configFields.value,
    getCapabilities: () => (props.store.capabilities.value.features || {}) as AccountToolbarCapabilities,
  }),
  callbacks: bridgeDeps.callbacks,
  detailApi: createAccountDetailApi(),
  syncModalScrollLock: bridgeDeps.syncModalScrollLock,
  actions,
  emailChangeDependencies: { ...bridgeDeps.emailChangeDependencies, request },
  c2aDependencies: { ...bridgeDeps.c2aDependencies, request },
  initialCapabilities: (props.store.capabilities.value.features || {}) as AccountToolbarCapabilities,
  teamBridge: bridgeDeps.teamBridge,
  request,
  onOpenSales: bridgeDeps.onOpenSales,
  onOpenBulkFromAccounts: bridgeDeps.onOpenBulkFromAccounts,
  onOpenTaskHistory: bridgeDeps.onOpenTaskHistory,
};

function onLoaded(instance: unknown): void {
  const shell = instance as AccountsDomainHandle & {
    openLiveLog: (email: string) => void;
  };
  shellBridge.openLiveLog = shell.openLiveLog;
  shellBridge.removeAcknowledgedSelection = shell.removeAcknowledgedSelection;
  activeHandle = shell;
  props.coordinator.registerHandle('accounts', shell);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('accounts', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('accounts', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="账号列表"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
