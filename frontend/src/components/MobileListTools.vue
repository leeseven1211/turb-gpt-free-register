<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue';

const props = withDefaults(
  defineProps<{
    label?: string;
    checked?: boolean;
    indeterminate?: boolean;
    disabled?: boolean;
    breakpoint?: number;
    container?: boolean;
  }>(),
  { breakpoint: 860 },
);
const emit = defineEmits<{ change: [checked: boolean] }>();
const query = props.container ? undefined : window.matchMedia?.(`(max-width: ${props.breakpoint}px)`);
const visible = ref(props.container || !!query?.matches);
function match() {
  visible.value = !!query?.matches;
}
query?.addEventListener?.('change', match);
onBeforeUnmount(() => query?.removeEventListener?.('change', match));
</script>

<template>
  <div v-if="visible" class="mobile-list-tools" :class="{ 'mobile-list-tools--container': container }">
    <label v-if="label" class="mobile-list-selection">
      <input
        type="checkbox"
        :aria-label="label"
        :checked="checked"
        :indeterminate="indeterminate"
        :disabled="disabled"
        @change="emit('change', ($event.target as HTMLInputElement).checked)"
      />
      全选本页
    </label>
    <div v-if="$slots.default" class="mobile-list-filters"><slot /></div>
  </div>
</template>

<style scoped>
.mobile-list-tools {
  display: var(--mobile-tools-display, flex);
  align-items: center;
  flex-wrap: wrap;
  flex: none;
  min-width: 0;
  gap: 0 10px;
  padding: 0 12px;
  background: var(--ui-color-surface);
  border-bottom: 1px solid var(--ui-color-border);
  color: var(--ui-color-text);
  font: 500 13px/1.4 var(--ui-font-sans);
}
.mobile-list-selection {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  min-height: 44px;
  white-space: nowrap;
  cursor: pointer;
}
.mobile-list-selection input[type='checkbox'] {
  flex: none;
  box-sizing: border-box;
  width: 18px;
  height: 18px;
  min-width: 18px;
  min-height: 18px;
  margin: 0;
  padding: 0;
  accent-color: var(--ui-color-brand);
}
.mobile-list-selection:has(:disabled) {
  opacity: 0.55;
  cursor: default;
}
.mobile-list-filters {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0 10px;
  min-width: 0;
}
.mobile-list-filters :deep(.tc-column-filter-trigger) {
  min-height: 44px;
  margin: 0;
  color: var(--ui-color-brand);
}
</style>
