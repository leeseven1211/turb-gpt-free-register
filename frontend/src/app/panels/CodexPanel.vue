<script setup lang="ts">
import { computed } from 'vue';
import type { AccountToolbarCapabilities } from '../../features/accounts/accountToolbar';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { CapabilitiesStore } from '../capabilitiesStore';
import type { CodexDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
  store: CapabilitiesStore;
}>();

const loadComponent = () => import('../../features/codex/CodexCredentials.vue');
const callbacks = {
  notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
  operationWorkers: () => props.store.getAccountOperationWorkers(),
  openTasks: (type?: string) =>
    void props.coordinator.openTasks({ filters: type ? { target: '', type } : {} }),
};
const domainProps = computed(() => ({
  callbacks,
  capabilities: (props.store.capabilities.value.features || {}) as AccountToolbarCapabilities,
}));

let activeHandle: CodexDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const owner = instance as CodexDomainHandle;
  activeHandle = {
    setVisible: owner.setVisible,
    setArchived: owner.setArchived,
    refresh: owner.refresh,
  };
  props.coordinator.registerHandle('codex', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('codex', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('codex', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="凭证列表"
    loading-text="正在加载授权凭证…"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
