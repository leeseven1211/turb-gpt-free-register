<script setup lang="ts">
import type { DetailLocation } from './useTaskDetailNavigation';

defineProps<{ location: DetailLocation | null }>();
const emit = defineEmits<{ return: [] }>();
</script>

<template>
  <nav v-if="location" class="tc-detail-navigation" aria-label="任务层级">
    <button type="button" :disabled="location.runId == null" @click="emit('return')">
      返回主任务 #{{ location.taskId }}
    </button>
    <small v-if="location.runId == null">主任务运行引用缺失，无法定位原执行。</small>
  </nav>
</template>
