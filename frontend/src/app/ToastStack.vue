<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { dismissToast, pauseToast, resumeToast, useToastItems } from '../shared/toastStore';

const items = useToastItems();
const container = ref<HTMLDivElement>();
let dialogObserver: MutationObserver | null = null;

function syncPopover(): void {
  const el = container.value as
    (HTMLDivElement & { showPopover?: () => void; hidePopover?: () => void }) | undefined;
  if (!el) return;
  const open = items.value.length > 0;
  if (open) {
    if (typeof el.showPopover === 'function') {
      try {
        const isOpen = typeof el.matches === 'function' && el.matches(':popover-open');
        const hasOpenDialog = Boolean(document.querySelector('dialog[open]'));
        if (isOpen && hasOpenDialog) el.hidePopover?.();
        if (!isOpen || hasOpenDialog) el.showPopover();
      } catch {
        // 忽略不支持顶层 popover 的环境异常。
      }
    }
    return;
  }
  if (typeof el.hidePopover === 'function') {
    try {
      if (typeof el.matches !== 'function' || el.matches(':popover-open')) el.hidePopover();
    } catch {
      // 忽略关闭 popover 时的状态竞态。
    }
  }
}

watch(
  () => items.value.length,
  () => {
    void nextTick(() => syncPopover());
  },
);

onMounted(() => {
  syncPopover();
  dialogObserver = new MutationObserver(() => {
    if (items.value.length > 0) syncPopover();
  });
  dialogObserver.observe(document.body, { subtree: true, attributes: true, attributeFilter: ['open'] });
});

onBeforeUnmount(() => {
  dialogObserver?.disconnect();
  dialogObserver = null;
});
</script>

<template>
  <div
    id="toast"
    ref="container"
    class="toast-stack"
    :class="{ show: items.length > 0 }"
    popover="manual"
    role="region"
    aria-label="系统通知"
    aria-live="polite"
  >
    <div
      v-for="item in items"
      :key="item.id"
      class="toast-item"
      :class="[
        `is-${item.tone}`,
        { 'is-visible': item.visible, 'is-leaving': item.leaving, 'is-pulsing': item.pulseSeq > 0 },
      ]"
      :data-toast-key="item.key"
      :data-toast-tone="item.tone"
      :role="item.tone === 'error' ? 'alert' : 'status'"
      @mouseenter="pauseToast(item.id)"
      @mouseleave="resumeToast(item.id)"
      @focusin="pauseToast(item.id)"
      @focusout="resumeToast(item.id)"
    >
      <span class="toast-icon" aria-hidden="true">
        <svg v-if="item.tone === 'success'" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="9" />
          <path d="m8.5 12.5 2.4 2.4 4.8-5.2" />
        </svg>
        <svg v-else-if="item.tone === 'error'" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="9" />
          <path d="m9.5 9.5 5 5M14.5 9.5l-5 5" />
        </svg>
        <svg v-else-if="item.tone === 'warning'" viewBox="0 0 24 24">
          <path d="M10.3 3.9 2.2 18a2 2 0 0 0 1.7 3h16.2a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
          <path d="M12 9v4.5" />
          <path d="M12 17h.01" />
        </svg>
        <svg v-else viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 10.5v5.5" />
          <path d="M12 7.5h.01" />
        </svg>
      </span>
      <div class="toast-body">
        <div v-if="item.title" class="toast-title">{{ item.title }}</div>
        <div v-if="item.message" class="toast-message">{{ item.message }}</div>
        <div v-if="item.details" class="toast-details">{{ item.details }}</div>
      </div>
      <button type="button" class="toast-close" aria-label="关闭通知" @click="dismissToast(item.id, false)">
        ×
      </button>
      <span
        v-if="item.duration > 0"
        :key="`prog-${item.id}-${item.pulseSeq}`"
        class="toast-progress"
        aria-hidden="true"
        :style="{ '--toast-duration': `${item.duration}ms` }"
      />
    </div>
  </div>
</template>
