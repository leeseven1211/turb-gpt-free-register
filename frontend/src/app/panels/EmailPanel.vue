<script setup lang="ts">
import { createEmailApi } from '../../api/email';
import { copyText } from '../../shared/clipboard';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { EmailDomainHandle } from '../domainContracts';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
}>();

const loadComponent = () => import('../../features/email/EmailPageShell.vue');
const domainProps = {
  api: createEmailApi(),
  initialVisible: false,
  initialView: 'list',
  deps: {
    visible: false,
    view: 'list' as const,
    notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
    clipboard: async (text: string) => {
      if (!(await copyText(text, false))) throw new Error('复制失败');
    },
    onInventoryChanged: () => props.coordinator.onEmailInventoryChanged(),
  },
};

let activeHandle: EmailDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const owner = instance as EmailDomainHandle;
  activeHandle = {
    setVisible: owner.setVisible,
    setView: owner.setView,
    refreshInventory: owner.refreshInventory,
    closeDialogs: owner.closeDialogs,
  };
  props.coordinator.registerHandle('email', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('email', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('email', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="邮箱资源"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
