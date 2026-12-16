<script setup lang="ts">
import type { AccountMoreMenuModel } from './presentation';

defineProps<{
  menu: AccountMoreMenuModel;
  stale: boolean;
}>();
</script>

<template>
  <template v-for="section in menu.sections" :key="section.title">
    <div class="ac-menu-group-label">{{ section.title }}</div>
    <button
      v-for="item in section.items"
      :key="item.label"
      type="button"
      v-bind="item.attrs"
      :class="{ danger: item.danger, 'feature-unavailable': item.unavailable }"
      :disabled="stale || item.disabled"
      :title="item.title"
    >
      {{ item.label }}
    </button>
  </template>
  <template v-if="menu.footer.length">
    <div class="ac-menu-divider" role="separator"></div>
    <button
      v-for="item in menu.footer"
      :key="item.label"
      type="button"
      v-bind="item.attrs"
      :class="{ danger: item.danger, 'feature-unavailable': item.unavailable }"
      :disabled="stale || item.disabled"
      :title="item.title"
    >
      {{ item.label }}
    </button>
  </template>
</template>
