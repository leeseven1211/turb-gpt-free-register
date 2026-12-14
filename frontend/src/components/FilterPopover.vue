<script setup lang="ts">
import ChoiceSurface from './ChoiceSurface.vue';

withDefaults(defineProps<{label: string; triggerLabel?: string; active?: boolean; summary?: string; open: boolean; wide?: boolean; sheet?: boolean; skipRestore?: boolean; doneOnTop?: boolean}>(), {sheet: true});
const emit = defineEmits<{'update:open': [boolean]}>();
</script>

<template>
  <ChoiceSurface :open="open" :label="`筛选${label}`" :sheet="sheet" :close-label="doneOnTop ? '完成' : '关闭'" @update:open="emit('update:open', $event)"
    @close-auto-focus="event => { if (skipRestore) event.preventDefault(); }"
    @escape-key-down="event=>{event.preventDefault();emit('update:open',false)}">
    <template #trigger>
      <slot name="trigger">
      <button type="button" class="tc-column-filter-trigger" :class="{'is-active': active}"
        :data-active="active ? '' : undefined" :aria-label="`筛选${label}`"
        :title="active ? `${label}：${summary || '已筛选'}` : `筛选${label}`">
        <span class="tc-column-filter-label">{{ triggerLabel || label }}</span>
        <svg class="tc-column-filter-icon" viewBox="0 0 16 16" width="14" height="14" fill="none" aria-hidden="true" focusable="false">
          <path d="M2 3h12L9.5 8.3V13l-3-1.5V8.3L2 3Z" stroke="currentColor" stroke-width="1.4" stroke-linejoin="round" />
        </svg>
      </button>
      </slot>
    </template>
    <template #default="{mobile}">
      <div class="tc-filter-popover list-filter-popover" :class="{'list-filter-popover--wide': wide}" :aria-label="`筛选${label}`">
        <div v-if="!mobile" class="tc-filter-popover-heading list-filter-popover__heading">筛选{{ label }}</div>
        <slot />
        <button v-if="!mobile" type="button" class="tc-filter-popover-close list-filter-popover__close" :aria-label="`关闭${label}筛选`" title="关闭筛选" @click="emit('update:open',false)">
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
.tc-column-filter-trigger {display:inline-flex;align-items:center;gap:5px;max-width:100%;white-space:nowrap;min-height:28px;margin-left:-4px;padding:2px 5px;border:0;border-radius:5px;background:transparent;color:inherit;font:inherit;text-align:left;cursor:pointer;transition:color .15s ease,background .15s ease}
.tc-column-filter-trigger svg {width:13px;height:13px;flex:none;fill:none;stroke:currentColor;stroke-width:1.6;opacity:.75;transition:opacity .15s ease,stroke-width .15s ease}
.tc-column-filter-trigger:hover,.tc-column-filter-trigger[data-state=open],.tc-column-filter-trigger.is-active {color:var(--ui-color-brand);background:rgba(91,92,226,.06)}
.tc-column-filter-trigger:hover svg,.tc-column-filter-trigger[data-state=open] svg,.tc-column-filter-trigger.is-active svg {opacity:1}
.tc-column-filter-trigger.is-active {font-weight:650}
.tc-column-filter-trigger.is-active svg {fill:var(--ui-color-brand-soft);stroke-width:2}
.tc-column-filter-trigger:focus-visible {outline:2px solid var(--ui-color-brand);outline-offset:2px}
/* Reka 的 Portal 根节点不透传 SFC scope 属性，使用组件专属全局类定位真实 DOM。 */
:global(.list-filter-popover) {display:flex;flex-direction:column;box-sizing:border-box;z-index:1200;width:280px;max-width:calc(100vw - 20px);max-height:min(520px,var(--reka-popover-content-available-height, 85dvh));overflow:auto;overscroll-behavior:contain;padding:14px;border:1px solid var(--ui-color-border);border-radius:12px;background:var(--ui-color-surface);color:var(--ui-color-text);box-shadow:0 12px 32px rgb(17 19 33 / 12%),0 2px 8px rgb(17 19 33 / 5%);font:13px/1.5 var(--ui-font-sans)}
:global(.list-filter-popover *) {box-sizing:border-box}
:global(.list-filter-popover.list-filter-popover--wide) {width:640px}
:global(.list-filter-popover > :not(button)),:global(.list-filter-popover fieldset) {min-width:0}
:global(.list-filter-popover :is(button,input,select)) {font:inherit}
:global(.list-filter-popover button) {cursor:pointer}
:global(.list-filter-popover :is(button,input,select):focus-visible) {outline:2px solid var(--ui-color-brand);outline-offset:2px}
/* The shell treats every input as a full-width text field. Restore native choice
   controls inside the portal, where the table's checkbox styles cannot apply. */
:global(.list-filter-popover input:is([type=radio],[type=checkbox])) {
  flex:none;width:16px;height:16px;min-height:0;min-width:0;margin:0;padding:0;
  accent-color:var(--ui-color-brand);
}
:global(.list-filter-popover input[type=radio]) {
  appearance:none;display:grid;place-items:center;width:15px;height:15px;
  border:1.5px solid var(--ui-color-border-strong);border-radius:50%;
  background:var(--ui-color-surface);cursor:pointer;
}
:global(.list-filter-popover input[type=radio]:checked) {
  border-color:var(--ui-color-brand);background:var(--ui-color-brand);
  box-shadow:inset 0 0 0 3px var(--ui-color-surface);
}
:global(.list-filter-popover :is(select,input:not([type=radio],[type=checkbox]))) {
  display:block;width:100%;min-width:0;min-height:36px;margin:0;padding:6px 10px;
  border:1px solid var(--ui-color-border-strong);border-radius:6px;
  background:var(--ui-color-surface);color:var(--ui-color-text);
  transition:border-color .15s ease,box-shadow .15s ease;
}
:global(.list-filter-popover :is(select,input:not([type=radio],[type=checkbox])):focus) {
  border-color:var(--ui-color-brand);box-shadow:0 0 0 3px rgba(91,92,226,.1);outline:none;
}
:global(.list-filter-popover .list-filter-options) {
  display:flex;flex-direction:column;gap:2px;min-width:0;max-height:340px;
  overflow:auto;margin:0;padding:0;border:0;
}
:global(.list-filter-popover .list-filter-option) {
  display:flex;align-items:center;gap:8px;min-height:34px;padding:6px 8px;
  border-radius:6px;cursor:pointer;overflow-wrap:anywhere;transition:background .12s ease,color .12s ease;
}
:global(.list-filter-popover .list-filter-option > span) {flex:1;min-width:0}
:global(.list-filter-popover .list-filter-option > :is(small,strong)) {
  flex:none;margin-inline-start:auto;color:var(--ui-color-text-secondary);font-variant-numeric:tabular-nums;
}
:global(.list-filter-popover .list-filter-option:hover) {background:var(--ui-color-surface-subtle)}
:global(.list-filter-popover .list-filter-option:has(input:checked)) {
  background:var(--ui-color-brand-soft);color:var(--ui-color-brand);font-weight:600;
}
:global(.list-filter-popover .list-filter-actions) {
  display:flex;align-items:center;gap:8px;justify-content:flex-end;
  margin-top:10px;padding-top:10px;border-top:1px solid var(--ui-color-border);
}
:global(.list-filter-popover .list-filter-actions > button) {
  min-height:32px;padding:4px 12px;border:1px solid var(--ui-color-border-strong);
  border-radius:6px;background:var(--ui-color-surface);color:var(--ui-color-text);
  font-size:12.5px;font-weight:500;
  transition:border-color .15s ease,background .15s ease,color .15s ease;
}
:global(.list-filter-popover .list-filter-actions > button:disabled) {
  opacity:.45;cursor:default;
}
:global(.list-filter-popover .list-filter-actions > button:hover:not(:disabled)) {
  border-color:#b9bfce;background:var(--ui-color-surface-subtle);
}
:global(.list-filter-popover .list-filter-actions > .list-filter-primary) {
  border-color:var(--ui-color-brand);background:var(--ui-color-brand);color:var(--ui-color-on-brand,#fff);
}
:global(.list-filter-popover .list-filter-actions > .list-filter-primary:hover:not(:disabled)) {
  border-color:var(--ui-color-brand-hover);background:var(--ui-color-brand-hover);
}
:global(.list-filter-popover .list-filter-search) {
  margin-bottom:8px;
}
:global(.list-filter-popover__heading) {flex:0 0 auto;font-size:13px;font-weight:650;margin:0 32px 12px 0;color:var(--ui-color-text)}
:global(.list-filter-popover__close) {position:absolute;top:10px;right:10px;display:grid;place-items:center;width:28px;height:28px;padding:0;border:0;border-radius:6px;background:transparent;color:var(--ui-color-text-secondary);transition:background .12s ease,color .12s ease}
:global(.list-filter-popover__close:hover) {background:var(--ui-color-surface-subtle);color:var(--ui-color-text)}
@media(max-width:680px) {
  :global(.list-filter-popover) {width:300px}
  :global(.list-filter-popover__close) {width:36px;height:36px}
  :global(.list-filter-popover :is(select,input:not([type=radio],[type=checkbox]))) {min-height:44px;font-size:16px}
  :global(.list-filter-popover .list-filter-option) {min-height:44px}
  :global(.list-filter-popover .list-filter-actions > button) {min-height:40px}
}
/* 手机弹层在对话框内独立滚动，底部操作区不随长选项变窄。 */
:global(.choice-sheet .list-filter-popover) {width:100%;max-height:none;max-width:none;min-height:0;overflow:auto;box-shadow:none;border:0;border-radius:0}
:global(.choice-sheet .list-filter-popover .list-filter-actions) {flex:none}
:global(.choice-sheet .list-filter-popover :is(input:not([type=radio],[type=checkbox]),select)) {min-height:44px;font-size:16px}
:global(.choice-sheet .list-filter-popover .list-filter-option) {min-height:44px;flex:none}
</style>
