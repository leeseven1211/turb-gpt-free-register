<script setup lang="ts">
import { createDashboardApi } from '../../api/dashboard';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { CapabilitiesStore } from '../capabilitiesStore';
import type { DashboardDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
  store: CapabilitiesStore;
}>();

const emit = defineEmits<{ navigate: [string] }>();
const loadComponent = () => import('../../features/dashboard/DashboardPage.vue');
const api = createDashboardApi(undefined, () => props.store.pendingCapabilities());
const domainProps = {
  api,
  deps: {
    notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
    onNavigate: (tab: string) => emit('navigate', tab),
    onConfig: (group: string) => props.coordinator.openConfigGroup(group),
    onCapabilities: (value: Parameters<AppCoordinator['onCapabilities']>[0]) =>
      props.coordinator.onCapabilities(value),
  },
};

let activeHandle: DashboardDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const owner = instance as DashboardDomainHandle;
  activeHandle = {
    setVisible: owner.setVisible,
    load: owner.load,
  };
  props.coordinator.registerHandle('overview', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('overview', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('overview', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="总览"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
