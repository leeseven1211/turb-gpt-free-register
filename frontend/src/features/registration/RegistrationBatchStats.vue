<script setup lang="ts">
import { formatCount, type Filter } from './registrationBatchPresentation';

defineProps<{
  displayedFilters: { key: Filter; label: string }[];
  counts: Record<Filter, number>;
  filter: Filter;
}>();
const emit = defineEmits<{ filter: [Filter] }>();
</script>

<template>
  <div class="registration-batch-meter" aria-hidden="true">
    <span
      v-for="item in displayedFilters.slice(1)"
      :key="item.key"
      :data-tone="item.key"
      :style="{ flexGrow: counts[item.key] }"
    ></span>
  </div>
  <div class="registration-batch-filters" role="group" aria-label="按批次任务状态筛选">
    <button
      v-for="item in displayedFilters"
      :key="item.key"
      type="button"
      :data-batch-filter="item.key"
      :aria-pressed="filter === item.key"
      @click="emit('filter', item.key)"
    >
      <span
        v-if="item.key !== 'all'"
        class="registration-status-dot"
        :data-tone="item.key"
        aria-hidden="true"
      ></span
      >{{ item.label }} {{ formatCount(counts[item.key]) }}
    </button>
  </div>
</template>
