<script setup lang="ts">
defineProps<{
  value: string;
  label: string;
  count?: number | null;
  checked: boolean;
  disabled?: boolean;
  queryKey?: string;
}>();
const emit = defineEmits<{ change: [checked: boolean] }>();
</script>

<template>
  <label class="list-filter-option">
    <input
      type="checkbox"
      :value="value"
      :checked="checked"
      :disabled="disabled"
      :data-query-filter="queryKey"
      @change="emit('change', ($event.target as HTMLInputElement).checked)"
    />
    <span>{{ label }}</span><small v-if="count != null">{{ count }}</small>
  </label>
</template>
