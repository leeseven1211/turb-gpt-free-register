<script setup lang="ts">
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { TaskCenterDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
}>();

const loadComponent = () => import('../../features/tasks/TaskCenter.vue');
const domainProps = {
  notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
  openTeam: (nav: unknown) => void props.coordinator.navigateTeams((nav as Record<string, unknown>) || {}),
  onBatch: (batchId: string, roundId?: string) =>
    void props.coordinator.openBulkNavigation('detail', { batch_id: batchId, round_id: roundId || '' }),
  onChanged: () => props.coordinator.refreshAccountsIfActive(),
};

let activeHandle: TaskCenterDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const owner = instance as TaskCenterDomainHandle;
  activeHandle = {
    setVisible: owner.setVisible,
    open: owner.open,
    refresh: owner.refresh,
    closeDetail: owner.closeDetail,
  };
  props.coordinator.registerHandle('tasks', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('tasks', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('tasks', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="任务中心"
    loading-text="正在加载任务中心…"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
