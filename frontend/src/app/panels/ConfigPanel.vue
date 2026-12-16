<script setup lang="ts">
import { computed, effectScope, onBeforeUnmount, ref, watch } from 'vue';
import { createConfigApi } from '../../api/config';
import type { ConfigApi } from '../../features/config/contracts';
import { useConfigActions } from '../../features/config/useConfigActions';
import { createConfigDraft } from '../../features/config/useConfigDraft';
import { notifyToast, type NotifyFn } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { CapabilitiesStore } from '../capabilitiesStore';
import type { ConfigDomainHandle } from '../domainContracts';
import { domainLoaders } from '../domainLoaders';
import LazyDomainHost from './LazyDomainHost.vue';

const props = withDefaults(
  defineProps<{
    coordinator?: AppCoordinator;
    store?: CapabilitiesStore;
    api?: ConfigApi;
    notify?: NotifyFn;
    initialActive?: boolean;
    onNavigateTasks?: (target: { registration?: boolean; types?: string[] }) => void;
  }>(),
  {
    initialActive: true,
  },
);

const loadComponent = domainLoaders.config;
const active = ref(props.initialActive);
const resolvedNotify: NotifyFn = props.notify ?? ((message, opts) => notifyToast(message, opts));
const owner = createConfigDraft({ api: props.api ?? createConfigApi(), notify: resolvedNotify });
const actionScope = effectScope();
const actions = actionScope.run(() =>
  useConfigActions(owner, {
    onNavigateTasks: (target) => {
      if (props.onNavigateTasks) {
        props.onNavigateTasks(target);
        return;
      }
      const types = target.registration ? ['registration', 'registration_resume'] : target.types || [];
      void props.coordinator?.openTasks({ filters: { type: types.join(',') } });
    },
    notify: resolvedNotify,
  }),
)!;
actions.setPageActive(active.value);
if (active.value) void owner.initialize();

const stopFields = watch(owner.fields, (fields) => props.store?.setConfigFields(fields), { immediate: true });
const stopSaved = owner.subscribeSaved(() => props.coordinator?.onConfigSaved());

const domainProps = computed(() => ({
  owner,
  actions,
  active: active.value,
  notify: resolvedNotify,
  onDirtyCountChange: (count: number) => props.store?.setConfigDirtyCount(count),
}));

let pageRef: { open(name: string): void } | null = null;

const handle: ConfigDomainHandle = {
  load: () =>
    owner.initialize().then(() => {
      props.coordinator?.onConfigReady();
    }),
  refresh: () =>
    owner.refresh({ force: true }).then(() => {
      props.coordinator?.onConfigReady();
    }),
  open: (name: string) => pageRef?.open(name),
  setVisible: (visible: boolean) => {
    active.value = visible;
    actions.setPageActive(visible);
    if (visible) void owner.initialize();
  },
};

function onLoaded(instance: unknown): void {
  pageRef = instance as { open(name: string): void };
  props.coordinator?.registerHandle('config', handle);
}

function onFailed(error: unknown): void {
  props.coordinator?.failHandle('config', error);
}

onBeforeUnmount(() => {
  stopFields();
  stopSaved();
  props.store?.setConfigDirtyCount(0);
  props.coordinator?.unregisterHandle('config', handle);
  actionScope.stop();
  owner.dispose();
});

defineExpose(handle);
</script>

<template>
  <LazyDomainHost
    title="配置"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
  />
</template>
