<script setup lang="ts">
import ChoiceSurface from './ChoiceSurface.vue';
import './filterPopover.css';

withDefaults(
  defineProps<{
    label: string;
    triggerLabel?: string;
    active?: boolean;
    summary?: string;
    open: boolean;
    wide?: boolean;
    sheet?: boolean;
    skipRestore?: boolean;
    doneOnTop?: boolean;
  }>(),
  { sheet: true },
);
const emit = defineEmits<{ 'update:open': [boolean] }>();
</script>

<template>
  <ChoiceSurface
    :open="open"
    :label="`筛选${label}`"
    :sheet="sheet"
    :close-label="doneOnTop ? '完成' : '关闭'"
    @update:open="emit('update:open', $event)"
    @close-auto-focus="
      (event) => {
        if (skipRestore) event.preventDefault();
      }
    "
    @escape-key-down="
      (event) => {
        event.preventDefault();
        emit('update:open', false);
      }
    "
  >
    <template #trigger>
      <slot name="trigger">
        <button
          type="button"
          class="tc-column-filter-trigger"
          :class="{ 'is-active': active }"
          :data-active="active ? '' : undefined"
          :aria-label="`筛选${label}`"
          :title="active ? `${label}：${summary || '已筛选'}` : `筛选${label}`"
        >
          <span class="tc-column-filter-label">{{ triggerLabel || label }}</span>
          <svg
            class="tc-column-filter-icon"
            viewBox="0 0 16 16"
            width="14"
            height="14"
            fill="none"
            aria-hidden="true"
            focusable="false"
          >
            <path
              d="M2 3h12L9.5 8.3V13l-3-1.5V8.3L2 3Z"
              stroke="currentColor"
              stroke-width="1.4"
              stroke-linejoin="round"
            />
          </svg>
        </button>
      </slot>
    </template>
    <template #default="{ mobile }">
      <div
        class="tc-filter-popover list-filter-popover"
        :class="{ 'list-filter-popover--wide': wide }"
        :aria-label="`筛选${label}`"
      >
        <div v-if="!mobile" class="tc-filter-popover-heading list-filter-popover__heading">
          筛选{{ label }}
        </div>
        <slot />
        <button
          v-if="!mobile"
          type="button"
          class="tc-filter-popover-close list-filter-popover__close"
          :aria-label="`关闭${label}筛选`"
          title="关闭筛选"
          @click="emit('update:open', false)"
        >
          <svg viewBox="0 0 16 16" width="16" height="16" fill="none" aria-hidden="true" focusable="false">
            <path d="m4 4 8 8M12 4l-8 8" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </button>
      </div>
    </template>
  </ChoiceSurface>
</template>

<style scoped>
/* 浮层由 Portal 挂到 body，基础样式随组件提供，不依赖使用方页面。 */
.tc-column-filter-trigger {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  max-width: 100%;
  white-space: nowrap;
  min-height: 28px;
  margin-left: -4px;
  padding: 2px 5px;
  border: 0;
  border-radius: 5px;
  background: transparent;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition:
    color 0.15s ease,
    background 0.15s ease;
}
.tc-column-filter-trigger svg {
  width: 13px;
  height: 13px;
  flex: none;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.6;
  opacity: 0.75;
  transition:
    opacity 0.15s ease,
    stroke-width 0.15s ease;
}
.tc-column-filter-trigger:hover,
.tc-column-filter-trigger[data-state='open'],
.tc-column-filter-trigger.is-active {
  color: var(--ui-color-brand);
  background: rgba(91, 92, 226, 0.06);
}
.tc-column-filter-trigger:hover svg,
.tc-column-filter-trigger[data-state='open'] svg,
.tc-column-filter-trigger.is-active svg {
  opacity: 1;
}
.tc-column-filter-trigger.is-active {
  font-weight: 650;
}
.tc-column-filter-trigger.is-active svg {
  fill: var(--ui-color-brand-soft);
  stroke-width: 2;
}
.tc-column-filter-trigger:focus-visible {
  outline: 2px solid var(--ui-color-brand);
  outline-offset: 2px;
}
</style>
