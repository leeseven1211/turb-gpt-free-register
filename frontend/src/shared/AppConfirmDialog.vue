<script setup lang="ts">
import { nextTick, onBeforeUnmount, ref, watch } from 'vue';
import { cancelActiveDialog, registerDialogHost, submitActiveDialog, useDialogState } from './dialogState';
import { useNativeDialog } from './useNativeDialog';
import './appConfirmDialog.css';

const active = useDialogState();
const dialog = ref<HTMLDialogElement>();
const inputEl = ref<HTMLInputElement>();
const draft = ref('');
const unregisterHost = registerDialogHost();

useNativeDialog(
  dialog,
  () => active.value !== null,
  () => true,
);

watch(
  () => active.value?.id,
  async () => {
    const req = active.value;
    if (!req) {
      draft.value = '';
      return;
    }
    draft.value = req.value;
    if (req.kind === 'prompt') {
      await nextTick();
      inputEl.value?.focus();
      inputEl.value?.select();
    }
  },
  { flush: 'post', immediate: true },
);

function backdropClick(event: MouseEvent): void {
  const el = dialog.value;
  if (!el || event.target !== el) return;
  const rect = el.getBoundingClientRect();
  if (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  ) {
    cancelActiveDialog();
  }
}

function submit(): void {
  if (!active.value) return;
  submitActiveDialog(active.value.kind === 'prompt' ? draft.value : undefined);
}

onBeforeUnmount(() => {
  unregisterHost();
});
</script>

<template>
  <dialog
    ref="dialog"
    class="app-confirm-dialog"
    :class="{ 'is-danger': active?.tone === 'danger' }"
    data-app-confirm-dialog
    role="alertdialog"
    aria-modal="true"
    :aria-labelledby="active ? 'appConfirmDialogTitle' : undefined"
    :aria-describedby="active ? 'appConfirmDialogMessage' : undefined"
    @cancel.prevent="cancelActiveDialog"
    @click="backdropClick"
  >
    <form v-if="active" class="app-confirm-dialog__form" @submit.prevent="submit">
      <header class="app-confirm-dialog__header">
        <h2 id="appConfirmDialogTitle" class="app-confirm-dialog__title">{{ active.title }}</h2>
      </header>
      <p id="appConfirmDialogMessage" class="app-confirm-dialog__message">{{ active.message }}</p>
      <div v-if="active.kind === 'prompt'" class="app-confirm-dialog__field">
        <input
          ref="inputEl"
          v-model="draft"
          type="text"
          class="app-confirm-dialog__input"
          data-app-confirm-input
          :aria-label="active.inputLabel"
          :placeholder="active.placeholder"
        />
      </div>
      <footer class="app-confirm-dialog__actions">
        <button
          type="button"
          class="app-confirm-dialog__btn"
          data-app-confirm-cancel
          @click="cancelActiveDialog"
        >
          {{ active.cancelLabel }}
        </button>
        <button
          type="submit"
          class="app-confirm-dialog__btn app-confirm-dialog__btn--confirm"
          :class="{ 'is-danger': active.tone === 'danger' }"
          data-app-confirm-submit
        >
          {{ active.confirmLabel }}
        </button>
      </footer>
    </form>
  </dialog>
</template>
