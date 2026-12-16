<script lang="ts">
import type { InjectionKey } from 'vue';

export const copyAccountEmailKey: InjectionKey<(email: string) => Promise<boolean>> =
  Symbol('copyAccountEmail');
</script>
<script setup lang="ts">
import { inject } from 'vue';

defineProps<{ email?: string | null; disabled?: boolean }>();
const copyEmail = inject(copyAccountEmailKey, undefined);
</script>
<template>
  <button
    v-if="email?.trim()"
    type="button"
    class="account-email-copy"
    :disabled="disabled || !copyEmail"
    aria-label="复制邮箱"
    title="复制邮箱"
    @click.stop="copyEmail?.(email.trim())"
  >
    <svg
      width="15"
      height="15"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="1.8"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <rect x="8" y="8" width="12" height="13" rx="2" />
      <path d="M15 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3" />
    </svg>
  </button>
</template>
<style scoped>
.account-email-copy {
  display: inline-grid;
  place-items: center;
  flex: none;
  width: 26px;
  height: 26px;
  padding: 0;
  border: 0;
  border-radius: 5px;
  color: var(--ui-color-text-secondary);
  background: transparent;
  cursor: pointer;
}
.account-email-copy:enabled:hover,
.account-email-copy:focus-visible {
  color: var(--ui-color-brand);
  background: var(--ui-color-brand-soft);
}
.account-email-copy:focus-visible {
  outline: 2px solid var(--ui-color-brand);
}
.account-email-copy:disabled {
  opacity: 0.45;
  cursor: default;
}
</style>
