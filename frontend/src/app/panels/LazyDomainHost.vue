<script setup lang="ts">
import { markRaw, onBeforeUnmount, onMounted, ref, shallowRef, watch, type Component } from 'vue';

const props = defineProps<{
  loader: () => Promise<{ default: Component }>;
  title: string;
  componentProps?: Record<string, unknown>;
  loadingText?: string;
}>();

const emit = defineEmits<{
  loaded: [unknown];
  failed: [unknown];
  unmounted: [];
}>();

const loadedComponent = shallowRef<Component>();
const instanceRef = shallowRef<unknown>(null);
const loading = ref(false);
const errorText = ref('');
let disposed = false;

async function load(): Promise<void> {
  if (loadedComponent.value || loading.value || disposed) return;
  loading.value = true;
  errorText.value = '';
  try {
    const mod = await props.loader();
    if (disposed) return;
    loadedComponent.value = markRaw(mod.default);
  } catch (error) {
    if (disposed) return;
    errorText.value = error instanceof Error ? error.message : String(error);
    emit('failed', error);
  } finally {
    loading.value = false;
  }
}

watch(instanceRef, (next) => {
  if (next) emit('loaded', next);
});

onMounted(() => {
  void load();
});

onBeforeUnmount(() => {
  disposed = true;
  emit('unmounted');
});
</script>

<template>
  <component :is="loadedComponent" v-if="loadedComponent" ref="instanceRef" v-bind="componentProps || {}" />
  <div v-else-if="errorText" class="domain-load-error">
    <p role="alert">{{ title }}加载失败：{{ errorText }}</p>
    <button type="button" class="jobs-tb-btn" @click="load">重新加载</button>
  </div>
  <p v-else-if="loading && loadingText" role="status">{{ loadingText }}</p>
</template>
