<script setup lang="ts">
import type { OperationRun, OperationTask, TaskId } from '../../../api/tasks';
import { formatDuration, label, statusTone } from '../presentation';

defineProps<{
  taskId: TaskId | null;
  task: OperationTask | null;
  target: TaskId;
  runSummary: OperationTask | OperationRun | null | undefined;
  runId: TaskId | null;
  runs: OperationRun[];
  selectedRun: OperationRun | undefined;
  loading: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
  close: [];
  selectRun: [event: Event];
}>();
</script>
<template>
  <header class="tc-detail-header">
    <h2 id="tc-detail-title">
      任务 #{{ taskId }} <span v-if="task">{{ label('task_type', task.task_type) }}</span>
    </h2>
    <span class="tc-detail-target" :title="String(target)" tabindex="0">{{ target }}</span>
    <div
      v-if="runSummary"
      class="tc-detail-status"
      :class="`tc-detail-status--${statusTone(runSummary.status)}`"
    >
      <strong>{{ label('status', runSummary.status) }}</strong><span
        >耗时 {{ formatDuration(runSummary.duration_ms) }}</span
      >
    </div>
    <label v-if="task" class="tc-detail-run"
      ><span>运行</span
      ><select
        :value="runId || ''"
        aria-label="选择执行实例"
        :disabled="runs.length < 2 && (!runId || !!selectedRun)"
        @change="emit('selectRun', $event)"
      >
        <option v-if="runId && !selectedRun" :value="runId" disabled>运行 #{{ runId }} 不可用</option>
        <option v-else-if="!runs.length" value="">暂无运行</option>
        <option v-for="run in runs" :key="run.id" :value="run.id">
          第 {{ run.run_no || '—' }} 次 · {{ label('status', run.status) }}
        </option>
      </select></label
    >
    <div class="tc-detail-header-actions">
      <button type="button" class="ui-refresh-button" :disabled="loading" @click="emit('refresh')">
        {{ loading ? '刷新中…' : '刷新' }}</button><button
        type="button"
        autofocus
        aria-label="关闭任务详情"
        @click="emit('close')"
      >
        关闭
      </button>
    </div>
  </header>
</template>
