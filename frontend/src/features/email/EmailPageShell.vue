<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue';
import type { EmailApi } from '../../api/email';
import type { EmailMountDependencies, LocalImportSource } from './contracts';
import { useEmailInventory } from './useEmailInventory';
import { useLocalImport } from './useLocalImport';
import { useButlerImport } from './useButlerImport';
import EmailInventory from './EmailInventory.vue';
import EmailLocalImport from './EmailLocalImport.vue';
import EmailButlerImport from './EmailButlerImport.vue';
import './email.css';
const props = defineProps<{
  api: EmailApi;
  deps: EmailMountDependencies;
  initialView?: string;
  initialVisible?: boolean;
}>();
const visible = ref(props.initialVisible || false),
  documentVisible = ref(!document.hidden);
const inventory = useEmailInventory(props.api, props.deps);
const importDeps: EmailMountDependencies = {
  ...props.deps,
  async onInventoryChanged() {
    void inventory.refresh();
    await props.deps.onInventoryChanged();
  },
};
const localImport = useLocalImport(props.api, importDeps);
const storage = {
  getItem: (key: string) => localStorage.getItem(key),
  setItem: (key: string, value: string) => localStorage.setItem(key, value),
  removeItem: (key: string) => localStorage.removeItem(key),
};
const butler = useButlerImport(props.api, importDeps, { storage });
const butlerLabel = computed(() =>
  butler.state.request
    ? butler.isRunning.value
      ? `Butler 导入中 · ${butler.state.batch?.imported || 0}/${butler.state.batch?.total || 0}`
      : '查看 Butler 导入'
    : '从 Butler 导入',
);
function applyVisibility() {
  const active = visible.value && documentVisible.value;
  inventory.setActive(active);
  localImport.setActive(active);
  butler.setActive(active);
}
function closeDialogs() {
  localImport.close();
  butler.close();
}
// 兼容旧宿主的子视图切换调用，邮箱池始终显示同一份库存。
function setView(_value: string) {}
function setVisible(value: boolean) {
  if (visible.value === value) return;
  visible.value = value;
  if (!value) closeDialogs();
  applyVisibility();
}
async function openImport(sourceValue?: LocalImportSource) {
  localImport.open(
    sourceValue ||
      (['outlook', 'generic_api', 'email_butler'].includes(inventory.state.filters.source)
        ? (inventory.state.filters.source as LocalImportSource)
        : 'outlook'),
  );
}
async function openButlerImport() {
  await butler.open();
}
function visibilityChanged() {
  documentVisible.value = !document.hidden;
  applyVisibility();
}
document.addEventListener('visibilitychange', visibilityChanged);
applyVisibility();
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', visibilityChanged);
  inventory.dispose();
  localImport.dispose();
  butler.dispose();
});
defineExpose({
  setView,
  setVisible,
  refreshInventory: inventory.refresh,
  openImport,
  openButlerImport,
  closeDialogs,
});
</script>
<template>
  <div class="em-page">
    <EmailInventory
      :owner="inventory"
      :active="visible && documentVisible"
      :butler-label="butlerLabel"
      @local-import="openImport()"
      @butler-import="openButlerImport"
    />
    <EmailLocalImport :owner="localImport" :active="visible && documentVisible" /><EmailButlerImport
      :owner="butler"
      :active="visible && documentVisible"
    />
  </div>
</template>
