<script setup lang="ts">
import { facetLabel } from '../../shared/facetLabels';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { ProxyDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
}>();

const loadComponent = () => import('../../features/proxy/ProxyTrafficPage.vue');
const domainProps = {
  deps: {
    view: 'pool' as const,
    facetLabel: (group: string, value: string) => facetLabel(group, value),
    notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
    openTask: (taskId: string | number, runId?: string | number | null) =>
      void props.coordinator.openTasks({ taskId, runId: runId || null }),
  },
};

let activeHandle: ProxyDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const page = instance as ProxyDomainHandle;
  activeHandle = {
    load: page.load,
    setVisible: page.setVisible,
    setView: page.setView,
    closeDetail: page.closeDetail,
  };
  props.coordinator.registerHandle('proxy', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('proxy', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('proxy', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="代理与流量"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
