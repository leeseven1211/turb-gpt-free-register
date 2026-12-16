<script setup lang="ts">
import FilterPopover from '../../components/FilterPopover.vue';
const props = defineProps<{
  field: string;
  label: string;
  current: string;
  disabled: boolean;
  count?: number;
  active?: boolean;
}>();
const emit = defineEmits<{ 'update:current': [field: string] }>();
function update(show: boolean) {
  if (show && !props.disabled) emit('update:current', props.field);
  else if (!show && props.current === props.field) emit('update:current', '');
}
</script>
<template>
  <FilterPopover
    sheet
    done-on-top
    :skip-restore="!!current && current !== field"
    :label="label"
    :open="current === field"
    @update:open="update"
  >
    <template #trigger>
      <button
        type="button"
        class="bulk-scope-trigger"
        :data-filter-field="field"
        :disabled="disabled"
        :aria-label="`筛选${label}`"
        :class="{ 'has-value': count || active }"
      >
        {{ label }}<span v-if="count" data-filter-count>{{ count }}</span>
        <svg viewBox="0 0 16 16" aria-hidden="true"><path d="m4 6 4 4 4-4" /></svg>
      </button>
    </template>
    <div class="bulk-scope-fields" :data-scope-panel="field"><slot /></div>
  </FilterPopover>
</template>
<style scoped>
.bulk-scope-trigger {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 10px;
  min-height: 36px;
  border: 1px solid var(--ui-color-border-strong);
  border-radius: 8px;
  background: var(--ui-color-surface);
  color: var(--ui-color-text);
  font: 500 12px/1.4 var(--ui-font-sans);
  cursor: pointer;
}
.bulk-scope-trigger[data-state='open'],
.bulk-scope-trigger.has-value {
  border-color: var(--ui-color-brand);
  color: var(--ui-color-brand);
  background: var(--ui-color-brand-soft);
}
.bulk-scope-trigger svg {
  width: 13px;
  height: 13px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.6;
}
.bulk-scope-trigger span {
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}
.bulk-scope-fields {
  display: grid;
  gap: 12px;
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
}
@media (max-width: 760px), (pointer: coarse) {
  .bulk-scope-trigger {
    min-height: 44px;
  }
}
</style>
