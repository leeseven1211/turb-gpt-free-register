<script setup lang="ts">
import type {
  JobProgressResponse,
  RegistrationBatch,
  RegistrationBatchSummary,
  RegistrationId,
  RegistrationJob,
} from '../../api/registration';
import { records, text } from '../tasks/detail/model';
import RegistrationProgress from './RegistrationProgress.vue';
import RegistrationBatchHeader from './RegistrationBatchHeader.vue';
import RegistrationBatchStats from './RegistrationBatchStats.vue';
import {
  formatCount,
  formatDiagnostic,
  isStructuredDiagnostic,
  status,
  type BatchAction,
} from './registrationBatchPresentation';
import { useRegistrationBatchPanel } from './useRegistrationBatchPanel';

const props = defineProps<{
  batch: RegistrationBatch | null;
  batches: RegistrationBatchSummary[];
  batchId: string;
  refreshGeneration: number;
  active: boolean;
  loading: boolean;
  error: string;
  actions: Record<BatchAction, boolean>;
  mutating: boolean;
  statusLabel: (value: unknown) => string;
  sourceLabel: (value: unknown) => string;
  driverLabel: (value: unknown) => string;
  readProgress: (id: RegistrationId, signal: AbortSignal) => Promise<JobProgressResponse>;
}>();
const emit = defineEmits<{
  select: [string];
  refresh: [];
  batchAction: [BatchAction];
  retry: [RegistrationJob];
  log: [RegistrationId, string?];
  child: [RegistrationId, RegistrationId | null];
}>();

const {
  filter,
  expandedId,
  focusFailure,
  rows,
  batchOptions,
  counts,
  displayedFilters,
  displayedRows,
  progressJob,
  progressError,
  batchStatus,
  batchDuration,
  rowSummaries,
  rowStatus,
  setFilter,
  toggleDetails,
  loadProgress,
} = useRegistrationBatchPanel(props);
</script>

<template>
  <section class="registration-batch" aria-labelledby="registration-batch-title" :aria-busy="loading">
    <RegistrationBatchHeader
      :batch="batch"
      :batch-id="batchId"
      :batch-options="batchOptions"
      :batch-status="batchStatus"
      :batch-duration="batchDuration"
      :counts="counts"
      :actions="actions"
      :mutating="mutating"
      @select="emit('select', $event)"
      @batch-action="emit('batchAction', $event)"
    />

    <div v-if="error" class="registration-batch-notice" role="alert">
      {{ error }} <button type="button" @click="emit('refresh')">刷新批次</button>
    </div>
    <p v-else-if="!batch || !rows.length" class="registration-batch-notice">
      {{ loading ? '正在读取任务批次…' : '暂无注册任务批次' }}
    </p>
    <template v-if="batch && counts.all">
      <RegistrationBatchStats
        :displayed-filters="displayedFilters"
        :counts="counts"
        :filter="filter"
        @filter="setFilter"
      />

      <article
        v-for="{ job, tone, result, identity, elapsed, started, completed } in rowSummaries"
        :key="String(job.id)"
        class="registration-batch-card"
        :data-tone="tone"
      >
        <div class="registration-batch-row">
          <div class="registration-batch-identity">
            <strong>{{
              job.email ||
              (['pending', 'queued', 'waiting'].includes(status(job)) ? '等待执行…' : '准备邮箱中…')
            }}</strong>
            <small>{{ identity }}</small>
          </div>
          <div class="registration-batch-result">
            <span class="registration-state" :data-tone="tone">{{ rowStatus(job) }}</span>
            <small v-if="result">{{ result }}</small>
          </div>
          <div v-if="elapsed || started || completed" class="registration-batch-timing">
            <strong v-if="elapsed">运行耗时 {{ elapsed }}</strong>
            <div class="registration-batch-dates">
              <small v-if="started"
                >开始
                <time :datetime="job.started_at || undefined" :title="started.full">{{
                  started.label
                }}</time></small
              >
              <small v-if="completed"
                >结束
                <time :datetime="job.completed_at || undefined" :title="completed.full">{{
                  completed.label
                }}</time></small
              >
            </div>
          </div>
          <div class="registration-batch-actions registration-batch-row-actions">
            <button
              type="button"
              :aria-label="`查看阶段 · ${job.email || `任务 #${job.id}`}`"
              :aria-expanded="expandedId === String(job.id)"
              :aria-controls="`registration-stages-${job.id}`"
              @click="toggleDetails(job)"
            >
              阶段
            </button>
            <button
              type="button"
              :aria-label="`查看日志 · ${job.email || `任务 #${job.id}`}`"
              @click="emit('log', job.id)"
            >
              日志
            </button>
            <button v-if="job.retryable" type="button" :disabled="mutating" @click="emit('retry', job)">
              {{ job.retry_label || '重试' }}
            </button>
          </div>
        </div>
        <div
          :id="`registration-stages-${job.id}`"
          class="registration-batch-evidence"
          :hidden="expandedId !== String(job.id)"
          :data-progress-state="
            expandedId === String(job.id)
              ? progressError
                ? 'error'
                : progressJob
                  ? 'ready'
                  : 'loading'
              : undefined
          "
        >
          <template v-if="expandedId === String(job.id)">
            <p v-if="progressError" class="registration-step-note" role="alert">
              {{ progressError }} <button type="button" @click="loadProgress(job)">重试读取</button>
            </p>
            <p v-else-if="!progressJob" class="registration-step-note" role="status">正在读取阶段详情…</p>
            <template v-if="progressJob">
              <RegistrationProgress
                :job="progressJob"
                :active="active"
                inline
                :focus-failure="focusFailure"
                @log="emit('log', job.id, $event)"
                @child="(taskId, runId) => emit('child', taskId, runId)"
              />
              <details v-if="progressJob.error_message">
                <summary>原始错误摘要</summary>
                <pre class="registration-diagnostic-code">{{
                  formatDiagnostic(progressJob.error_message)
                }}</pre>
              </details>
              <details
                v-if="records(progressJob.attempts).length || records(progressJob.route_attempts).length"
              >
                <summary>尝试与线路记录</summary>
                <div
                  v-for="attempt in records(progressJob.attempts)"
                  :key="text(attempt.id || attempt.attempt_id)"
                  class="registration-attempt-item"
                >
                  <span class="registration-attempt-head">{{ statusLabel(attempt.status) }}</span>
                  <pre
                    v-if="isStructuredDiagnostic(attempt.error_message)"
                    class="registration-diagnostic-code"
                    >{{ formatDiagnostic(attempt.error_message) }}</pre>
                  <p v-else>{{ attempt.error_message || '已记录' }}</p>
                </div>
                <div
                  v-for="route in records(progressJob.route_attempts)"
                  :key="text(route.route_attempt_no)"
                  class="registration-attempt-item"
                >
                  <span class="registration-attempt-head">线路尝试 {{ route.route_attempt_no || 1 }}</span>
                  <pre
                    v-if="isStructuredDiagnostic(route.retry_reason)"
                    class="registration-diagnostic-code"
                    >{{ formatDiagnostic(route.retry_reason) }}</pre>
                  <p v-else>{{ route.retry_reason || statusLabel(route.status) }}</p>
                </div>
              </details>
            </template>
          </template>
        </div>
      </article>
      <p v-if="!displayedRows.length" class="registration-batch-notice">没有符合条件的任务</p>
      <p class="registration-batch-footer registration-hint" aria-live="polite">
        显示 {{ formatCount(displayedRows.length) }} 条任务
      </p>
    </template>
  </section>
</template>
