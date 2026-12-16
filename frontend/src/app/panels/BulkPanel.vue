<script setup lang="ts">
import { createBulkApi } from '../../api/bulk';
import type { BulkNavigation, BulkStorage } from '../../features/bulk/contracts';
import { createBulkIntent } from '../../features/bulk/useBulkIntent';
import { accountQuery } from '../../features/accounts/accountQuery';
import { createAccountQueryAdapter } from '../../features/accounts/queryAdapter';
import { facetLabel } from '../../shared/facetLabels';
import { formatDateTime } from '../../shared/time';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { BulkDomainHandle } from '../domainContracts';
import type { ConsoleNavigation } from '../navigation';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
  nav: ConsoleNavigation;
}>();

const loadComponent = () => import('../../features/bulk/BulkPageShell.vue');
const api = createBulkApi();
const storage: BulkStorage = {
  get length() {
    return window.sessionStorage.length;
  },
  key: (index) => window.sessionStorage.key(index),
  getItem: (key) => window.sessionStorage.getItem(key),
  setItem: (key, value) => window.sessionStorage.setItem(key, value),
  removeItem: (key) => window.sessionStorage.removeItem(key),
};
const intents = createBulkIntent(
  api,
  storage,
  () => globalThis.crypto?.randomUUID?.() || `bulk-${Date.now()}-${Math.random().toString(36).slice(2)}`,
);

const domainProps = {
  initialNavigation: props.coordinator.getBulkState() as BulkNavigation,
  deps: {
    api,
    intents,
    storage,
    adapter: createAccountQueryAdapter(accountQuery),
    callbacks: {
      navigate() {},
      updateNavigation() {},
      notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
      formatDateTime: (value: unknown) => (value ? formatDateTime(value) : '—'),
      facetLabel: (group: string, value: string) => facetLabel(group, value),
      openTask: (taskId: string | number, runId?: string | number | null) =>
        void props.coordinator.openTaskDetail(taskId, runId || null),
    },
    onNavigation: (navState: BulkNavigation, mode: 'push' | 'replace') => {
      props.coordinator.restoreBulkState(navState as unknown as Record<string, unknown>);
      props.nav.activateTab('bulk', true, 'none');
      props.nav.recordNavigationHistory(mode);
    },
    isVisible: () => props.nav.activeTab.value === 'bulk' && !document.hidden,
    now: Date.now,
  },
};

let activeHandle: BulkDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const shell = instance as BulkDomainHandle;
  activeHandle = {
    setVisible: shell.setVisible,
    activate: shell.activate,
    navigationState: shell.navigationState,
    restoreNavigation: shell.restoreNavigation,
    fromAccounts: shell.fromAccounts,
  };
  props.coordinator.registerHandle('bulk', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('bulk', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('bulk', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="批量任务"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
