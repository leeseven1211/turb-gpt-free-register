<script setup lang="ts">
import { computed } from 'vue';
import { createSalesApi } from '../../api/sales';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { CapabilitiesStore } from '../capabilitiesStore';
import type { SalesDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
  store: CapabilitiesStore;
}>();

const loadComponent = () => import('../../features/sales/SalesPage.vue');
const api = createSalesApi();
const domainProps = computed(() => ({
  api,
  notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
  executorId: props.store.salesExecutorId.value,
  openTask: (taskId: string, runId?: string) => void props.coordinator.openTasks({ taskId, runId }),
  initialVisible: false,
}));

let activeHandle: SalesDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const page = instance as SalesDomainHandle;
  activeHandle = {
    setVisible: page.setVisible,
    refresh: page.refresh,
    addAccounts: page.addAccounts,
    closeDialogs: page.closeDialogs,
  };
  props.coordinator.registerHandle('sales', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('sales', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('sales', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="贩卖区"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
