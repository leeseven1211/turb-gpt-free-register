<script setup lang="ts">
import type { SalesApi } from '../../api/sales';
import { jobActionLabel, jobItems, jobStatusLabel, jobSummary } from './salesPresentation';

defineProps<{
  jobs: Awaited<ReturnType<SalesApi['jobs']>>['jobs'];
  loading: boolean;
  error: string;
}>();

const emit = defineEmits<{
  refresh: [];
  close: [];
  openTask: [taskId: string, runId?: string];
}>();

function handleOpenTask(value: unknown) {
  const job = (value && typeof value === 'object' ? value : {}) as Record<string, unknown>;
  const taskId = String(job.task_id || '');
  const runId = job.run_id == null ? undefined : String(job.run_id);
  if (taskId || runId) emit('openTask', taskId, runId);
}
</script>

<template>
  <section
    class="sales-dialog sales-dialog--wide"
    role="dialog"
    aria-modal="true"
    aria-labelledby="salesJobsTitle"
  >
    <header>
      <div>
        <h2 id="salesJobsTitle">任务回执</h2>
        <p>销售同步与上架任务按逐项结果展示，未知结果仍可重试。</p>
      </div>
      <button type="button" class="ui-button" :disabled="loading" @click="emit('refresh')">刷新回执</button>
      <button type="button" class="ui-button" @click="emit('close')">关闭</button>
    </header>
    <div class="sales-dialog-body sales-jobs">
      <p v-if="loading" class="sales-empty">正在读取任务回执…</p>
      <p v-else-if="error" class="sales-notice sales-notice--warning" role="alert">
        {{ error }} <button type="button" class="ui-link" @click="emit('refresh')">重试</button>
      </p>
      <p v-else-if="!jobs.length" class="sales-empty">暂无销售任务。</p>
      <article v-for="job in jobs" :key="String(job.id)">
        <strong>{{ jobActionLabel(job.action) }} · {{ jobStatusLabel(job.status) }}</strong>
        <span>
          任务 {{ job.task_id || job.id }}
          <template v-if="job.error_code"> · {{ job.error_code }}</template>
        </span>
        <small v-if="job.error_message">{{ job.error_message }}</small>
        <pre v-if="job.result_summary">{{ jobSummary(job.result_summary) }}</pre>
        <ul v-if="jobItems(job).length">
          <li v-for="(result, index) in jobItems(job)" :key="`${String(job.id)}-${index}`">
            #{{ result.id ?? '—' }} · {{ jobStatusLabel(String(result.status || '')) }} ·
            {{ result.error_code || '完成' }}
            <template v-if="result.message">：{{ result.message }}</template>
          </li>
        </ul>
        <button v-if="job.task_id || job.run_id" type="button" class="ui-link" @click="handleOpenTask(job)">
          查看任务详情
        </button>
      </article>
    </div>
  </section>
</template>
