<script setup lang="ts">
import type { RegistrationBatch, RegistrationBatchSummary } from '../../api/registration';
import { formatCount, optionLabel, type BatchAction } from './registrationBatchPresentation';

defineProps<{
  batch: RegistrationBatch | null;
  batchId: string;
  batchOptions: RegistrationBatchSummary[];
  batchStatus: { label: string; tone: string };
  batchDuration: string;
  counts: { all: number };
  actions: Record<BatchAction, boolean>;
  mutating: boolean;
}>();
const emit = defineEmits<{
  select: [string];
  batchAction: [BatchAction];
}>();
</script>

<template>
  <header class="registration-batch-header">
    <div>
      <div class="registration-batch-title">
        <h2 id="registration-batch-title">任务批次进度</h2>
        <span v-if="batch" class="registration-state" :data-tone="batchStatus.tone">{{
          batchStatus.label
        }}</span>
        <span v-if="batch?.projection_delayed" class="registration-hint">进度同步中</span>
      </div>
      <p v-if="batch" class="registration-hint registration-batch-meta">
        <span>{{ formatCount(batch.total ?? counts.all) }} 个任务</span>
        <span v-if="batch.workers">并发 {{ batch.workers }}</span>
        <span v-if="batchDuration">批次耗时 {{ batchDuration }}</span>
      </p>
    </div>
    <div v-if="batchOptions.length" class="registration-batch-actions">
      <select
        :value="batchId"
        aria-label="选择任务批次"
        @change="emit('select', ($event.target as HTMLSelectElement).value)"
      >
        <option
          v-for="option in batchOptions"
          :key="String(option.batch_id)"
          :value="String(option.batch_id)"
        >
          {{ optionLabel(option) }}
        </option>
      </select>
      <button
        v-if="actions.stopBatch"
        type="button"
        :disabled="mutating"
        @click="emit('batchAction', 'stopBatch')"
      >
        停止运行
      </button>
      <button
        v-if="actions.cancelBatch"
        type="button"
        :disabled="mutating"
        @click="emit('batchAction', 'cancelBatch')"
      >
        取消排队
      </button>
      <button
        v-if="actions.retryBatch"
        type="button"
        :disabled="mutating"
        @click="emit('batchAction', 'retryBatch')"
      >
        重跑失败
      </button>
    </div>
  </header>
</template>
