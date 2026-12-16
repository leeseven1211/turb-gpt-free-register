<script setup lang="ts">
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger, Primitive } from 'reka-ui';
import { onBeforeUnmount, ref, useId, watch, watchEffect } from 'vue';
import { useNativeDialog } from '../shared/useNativeDialog';

const props = defineProps<{
  open: boolean;
  label: string;
  sheet?: boolean;
  keepInput?: boolean;
  closeLabel?: string;
}>();
const emit = defineEmits<{
  'update:open': [value: boolean];
  openAutoFocus: [event: Event];
  closeAutoFocus: [event: Event];
  escapeKeyDown: [event: KeyboardEvent];
}>();
const id = `choice-${useId()}`;
const dialog = ref<HTMLDialogElement>();
const viewport = window.visualViewport;
const media =
  props.sheet &&
  typeof HTMLDialogElement !== 'undefined' &&
  typeof HTMLDialogElement.prototype.showModal === 'function'
    ? window.matchMedia?.('(max-width: 760px), (pointer: coarse)')
    : undefined;
const mobile = ref(!!media?.matches);
function updateMode() {
  if (!props.open) mobile.value = !!media?.matches;
}
media?.addEventListener?.('change', updateMode);
onBeforeUnmount(() => media?.removeEventListener?.('change', updateMode));
const { present } = useNativeDialog(dialog, () => mobile.value && props.open);
watch(() => props.open, updateMode, { flush: 'post' });
function fit() {
  if (!viewport || !dialog.value) return;
  dialog.value.style.setProperty('--choice-top', `${viewport.offsetTop}px`);
  dialog.value.style.setProperty('--choice-height', `${viewport.height}px`);
}
watchEffect((cleanup) => {
  if (!mobile.value || !props.open || !viewport) return;
  fit();
  window.addEventListener('resize', fit);
  viewport.addEventListener('resize', fit);
  viewport.addEventListener('scroll', fit);
  cleanup(() => {
    window.removeEventListener('resize', fit);
    viewport.removeEventListener('resize', fit);
    viewport.removeEventListener('scroll', fit);
  });
});
function launch(event: MouseEvent) {
  if (props.open || event.defaultPrevented) return;
  const trigger = event.currentTarget as HTMLElement;
  emit('update:open', true);
  fit();
  present(trigger);
  if (props.keepInput) emit('openAutoFocus', new Event('openAutoFocus', { cancelable: true }));
}
function close() {
  emit('update:open', false);
}
function escape(event: KeyboardEvent) {
  if (event.isComposing) event.preventDefault();
  else emit('escapeKeyDown', event);
}
</script>

<template>
  <template v-if="mobile">
    <Primitive
      as-child
      aria-haspopup="dialog"
      :aria-controls="id"
      :aria-expanded="open"
      :data-state="open ? 'open' : 'closed'"
      @click="launch"
    >
      <slot name="trigger" />
    </Primitive>
    <Teleport to="body">
      <dialog
        :id="id"
        ref="dialog"
        class="choice-sheet"
        :aria-label="label"
        @cancel.prevent="close"
        @click.self="close"
        @keydown.esc="escape"
      >
        <section class="choice-sheet__card">
          <div class="choice-sheet__head">
            <strong>{{ label }}</strong>
            <button type="button" :aria-label="`${closeLabel || '完成'}${label}`" @click="close">
              {{ closeLabel || '完成' }}
            </button>
          </div>
          <slot v-if="open || keepInput" :mobile="true" />
        </section>
      </dialog>
    </Teleport>
  </template>
  <PopoverRoot v-else :open="open" :modal="false" @update:open="emit('update:open', $event)">
    <PopoverTrigger as-child><slot name="trigger" /></PopoverTrigger>
    <PopoverPortal>
      <PopoverContent
        as-child
        side="bottom"
        align="start"
        :side-offset="6"
        :collision-padding="10"
        hide-when-detached
        @open-auto-focus="emit('openAutoFocus', $event)"
        @close-auto-focus="emit('closeAutoFocus', $event)"
        @escape-key-down="escape"
      >
        <slot :mobile="false" />
      </PopoverContent>
    </PopoverPortal>
  </PopoverRoot>
</template>

<style scoped>
.choice-sheet:not([open]) {
  display: none;
}
.choice-sheet[open] {
  position: fixed;
  inset: var(--choice-top, 0px) 0 auto;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  width: 100%;
  max-width: none;
  height: min(100dvh, var(--choice-height, 100dvh));
  max-height: none;
  padding: 12px;
  padding-bottom: max(12px, env(safe-area-inset-bottom));
  box-sizing: border-box;
  margin: 0;
  background: transparent;
  border: 0;
  overflow: hidden;
  overscroll-behavior: contain;
  color: var(--ui-color-text);
}
.choice-sheet::backdrop {
  background: rgb(15 23 42 / 40%);
}
.choice-sheet__card {
  display: flex;
  flex-direction: column;
  width: min(480px, 100%);
  min-width: 0;
  max-height: 100%;
  border-radius: 16px;
  overflow: hidden;
  background: var(--ui-color-surface, #fff);
  box-shadow: 0 6px 32px rgb(15 23 42 / 15%);
}
.choice-sheet__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 6px 12px 6px 16px;
  flex: none;
  font: 15px/1.4 var(--ui-font-sans, system-ui);
  border-bottom: 1px solid var(--ui-color-border);
}
.choice-sheet__head button {
  min-height: 44px;
  min-width: 56px;
  padding: 0 10px;
  border: none;
  border-radius: 9px;
  color: var(--ui-color-brand, #5050d9);
  background: var(--ui-color-brand-soft, #eef0ff);
  font: inherit;
  font-weight: 600;
}
.choice-sheet__card > :slotted(*) {
  min-height: 0;
  max-height: none;
  max-width: none;
  width: 100%;
  box-shadow: none;
  border: 0;
  border-radius: 0;
  overscroll-behavior: contain;
}
</style>
