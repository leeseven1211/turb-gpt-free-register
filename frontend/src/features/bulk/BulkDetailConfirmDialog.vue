<script setup lang="ts">
import {
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogOverlay,
  AlertDialogPortal,
  AlertDialogRoot,
  AlertDialogTitle,
} from 'reka-ui';
import type { BulkConfirmation } from './useBulkDetail';

defineProps<{
  confirmation: BulkConfirmation | null;
}>();

const emit = defineEmits<{
  cancel: [];
  confirm: [];
  closeAutoFocus: [event: Event];
}>();
</script>
<template>
  <AlertDialogRoot
    :open="!!confirmation"
    @update:open="
      (open) => {
        if (!open) emit('cancel');
      }
    "
    ><AlertDialogPortal
      ><AlertDialogOverlay class="bulk-vue-overlay" /><AlertDialogContent
        class="bulk-vue-dialog"
        @escape-key-down="
          (event) => {
            event.preventDefault();
            emit('cancel');
          }
        "
        @close-auto-focus="emit('closeAutoFocus', $event)"
        ><AlertDialogTitle>{{ confirmation?.title }}</AlertDialogTitle
        ><AlertDialogDescription>{{ confirmation?.description }}</AlertDialogDescription>
        <p>范围：{{ confirmation?.scopeLabel }} · 预计账号：{{ confirmation?.count }} 个</p>
        <div class="bulk-vue-dialog-actions">
          <AlertDialogCancel class="jobs-tb-btn" data-confirm-cancel @click="emit('cancel')"
            >返回</AlertDialogCancel
          ><button
            type="button"
            class="jobs-tb-btn jobs-tb-btn--danger"
            data-confirm-submit
            @click="emit('confirm')"
          >
            {{ confirmation?.label }}
          </button>
        </div></AlertDialogContent
      ></AlertDialogPortal
    ></AlertDialogRoot
  >
</template>
