import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { isAbort } from '../../api/client';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import type {
  JobProgressResponse,
  RegistrationBatch,
  RegistrationBatchSummary,
  RegistrationId,
  RegistrationJob,
} from '../../api/registration';
import { object } from '../tasks/detail/model';
import {
  category,
  duration,
  filters,
  rowResult,
  rowTime,
  status,
  type Filter,
} from './registrationBatchPresentation';

interface BatchPanelProps {
  batch: RegistrationBatch | null;
  batches: RegistrationBatchSummary[];
  batchId: string;
  refreshGeneration: number;
  active: boolean;
  statusLabel: (value: unknown) => string;
  sourceLabel: (value: unknown) => string;
  driverLabel: (value: unknown) => string;
  readProgress: (id: RegistrationId, signal: AbortSignal) => Promise<JobProgressResponse>;
}

export function useRegistrationBatchPanel(props: BatchPanelProps) {
  const filter = ref<Filter>('all');
  const expandedId = ref<string | null>(null);
  const focusFailure = ref(false);
  const rows = computed(() => props.batch?.items || []);
  const batchOptions = computed(() => {
    if (
      props.batch &&
      !props.batches.some((batch) => String(batch.batch_id) === String(props.batch?.batch_id))
    ) {
      return [props.batch, ...props.batches];
    }
    return props.batches;
  });
  // 按当前批次各槽位的最新尝试计数，保证筛选数量与任务行一致。
  const counts = computed(() => {
    const result = { all: rows.value.length, success: 0, failed: 0, running: 0, queued: 0, other: 0 };
    for (const row of rows.value) result[category(row)]++;
    return result;
  });
  const displayedFilters = computed(() =>
    filters.filter((item) => item.key !== 'other' || counts.value.other || filter.value === 'other'),
  );
  const displayedRows = computed(() =>
    filter.value === 'all' ? rows.value : rows.value.filter((row) => category(row) === filter.value),
  );
  const expandedJob = computed(() => displayedRows.value.find((job) => String(job.id) === expandedId.value));
  const progressJob = ref<RegistrationJob>();
  const progressError = ref('');
  const progressRequest = useAbortableRequest();
  const batchStatus = computed(() => {
    const value = counts.value;
    if (!value.all) return { label: '暂无任务', tone: 'other' };
    if (value.running) return { label: '运行中', tone: 'running' };
    if (value.queued) return { label: '排队中', tone: 'queued' };
    if (value.failed) return { label: value.failed === value.all ? '失败' : '部分失败', tone: 'failed' };
    if (value.success === value.all) return { label: '已完成', tone: 'success' };
    return { label: '已结束', tone: 'other' };
  });
  const batchDuration = computed(() => duration(props.batch?.started_at, props.batch?.completed_at));
  const rowSummaries = computed(() => {
    // 批次轮询返回新摘要时刷新运行中的耗时。
    const now = Date.now();
    return displayedRows.value.map((job) => {
      const tone = category(job);
      const running = tone === 'running';
      return {
        job,
        tone,
        result: rowResult(job, tone),
        identity: [
          `#${job.id}`,
          job.email_source && props.sourceLabel(job.email_source),
          job.registration_driver && props.driverLabel(job.registration_driver),
          typeof job.retry_count === 'number' && `人工重试 ${job.retry_count} 次`,
        ]
          .filter(Boolean)
          .join(' · '),
        elapsed: duration(job.started_at, job.completed_at, running ? now : undefined),
        started: rowTime(job.started_at),
        completed: rowTime(job.completed_at),
      };
    });
  });
  function rowStatus(job: RegistrationJob) {
    if (job.debug_state === 'paused') return '调试暂停';
    return props.statusLabel(job.display_status || status(job));
  }
  function setFilter(value: Filter) {
    filter.value = value;
    expandedId.value = null;
    focusFailure.value = false;
    if (value === 'failed' && displayedRows.value.length === 1) {
      expandedId.value = String(displayedRows.value[0]!.id);
      focusFailure.value = true;
    }
  }
  function toggleDetails(job: RegistrationJob) {
    const id = String(job.id);
    expandedId.value = expandedId.value === id ? null : id;
    focusFailure.value = expandedId.value !== null && category(job) === 'failed';
  }
  function resetProgress() {
    progressRequest.cancel();
    progressJob.value = undefined;
    progressError.value = '';
  }
  const runId = (job?: RegistrationJob) => String(job?.operation_run_id ?? '');
  async function loadProgress(job: RegistrationJob) {
    if (progressRequest.active() || !props.active) return;
    const req = progressRequest.start();
    progressError.value = '';
    try {
      const result = await props.readProgress(job.id, req.signal);
      if (!req.isCurrent() || req.signal.aborted) return;
      if (
        !result.ok ||
        !result.job ||
        String(result.job.id) !== String(job.id) ||
        !Array.isArray(object(result.job.progress).main_steps)
      ) {
        throw new Error('阶段详情读取失败，请重试');
      }
      if (runId(job) && runId(job) !== runId(result.job)) {
        throw new Error('当前执行已更新，请刷新批次后重试');
      }
      progressJob.value = result.job;
    } catch (error) {
      if (req.isCurrent() && !req.signal.aborted && !isAbort(error)) {
        progressError.value = error instanceof Error ? error.message : '阶段详情读取失败，请重试';
      }
    } finally {
      req.finish();
    }
  }
  watch(
    () => props.batchId,
    () => setFilter('all'),
  );
  watch(
    [() => props.active, () => props.batchId, expandedJob, () => props.refreshGeneration],
    ([active, batchId, job, generation], [, previousBatch, previousJob, previousGeneration]) => {
      if (!active || !job) {
        resetProgress();
        if (active && props.batch && expandedId.value !== null) {
          expandedId.value = null;
          focusFailure.value = false;
        }
        return;
      }
      const changed =
        batchId !== previousBatch ||
        String(job.id) !== String(previousJob?.id) ||
        runId(job) !== runId(previousJob) ||
        status(job) !== (previousJob && status(previousJob));
      const refreshed = generation !== previousGeneration;
      if (changed || refreshed) resetProgress();
      if (
        changed ||
        refreshed ||
        (!progressJob.value && !progressError.value) ||
        category(job) === 'running'
      ) {
        void loadProgress(job);
      }
    },
  );
  onBeforeUnmount(resetProgress);

  return {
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
  };
}
