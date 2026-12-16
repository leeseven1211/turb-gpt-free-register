<script setup lang="ts">
import { createRegistrationApi } from '../../api/registration';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { RegistrationDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
}>();

const loadComponent = () => import('../../features/registration/RegistrationPage.vue');
const domainProps = {
  deps: {
    api: createRegistrationApi(),
    notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
    openTask: (taskId: string | number, runId?: string | number | null, stepId?: string | null) =>
      props.coordinator.openTaskDetail(taskId, runId ?? null, stepId ?? null),
  },
};

let activeHandle: RegistrationDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const page = instance as RegistrationDomainHandle;
  activeHandle = {
    setVisible: page.setVisible,
    load: page.load,
    ensureMeta: page.ensureMeta,
    loadSummary: page.loadSummary,
    renderEmailSupply: page.renderEmailSupply,
    applySummary: page.applySummary,
    setBatch: page.setBatch,
    create: page.create,
    action: page.action,
    runAction: page.runAction,
    openLog: page.openLog,
    closeDetail: page.closeDetail,
  };
  props.coordinator.registerHandle('register', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('register', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('register', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="注册中心"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
