import { computed, onScopeDispose, ref, shallowRef } from 'vue';
import { tasksApi, type OperationTask, type TaskId } from '../../../api/tasks';
import { taskId as normalizeTaskId, optionalTaskId, sameTaskId } from '../../../api/taskIds';
import { useAbortableRequest } from '../../../shared/useAbortableRequest';
import { isActive } from '../presentation';
import type { DetailTab, Progress } from './model';
import { detailReadMessage as message } from './readContext';
import { useTaskEventStream } from './useTaskEventStream';
import { useTaskLogStream } from './useTaskLogStream';

type DetailApi = Pick<typeof tasksApi, 'detail' | 'progress' | 'events' | 'logs'>;

/** 每个详情实例拥有自己的请求代次、游标和轮询，不读取旧页面全局状态。 */
export function useTaskDetail(api: DetailApi = tasksApi, onTerminal: () => void = () => {}) {
  const opened = ref(false);
  const visible = ref(true);
  const taskId = ref<TaskId | null>(null);
  const runId = ref<TaskId | null>(null);
  const task = shallowRef<OperationTask | null>(null);
  const progress = shallowRef<Progress | null>(null);
  const tab = ref<DetailTab>('events');
  const stepFilter = ref<string | null>(null);
  const error = ref('');
  const progressError = ref('');
  const loading = ref(false);
  const runs = computed(() => task.value?.runs || []);
  const selectedRun = computed(() => runs.value.find((run) => sameTaskId(run.id, runId.value)));
  const request = useAbortableRequest();
  let activeHandle = request.start();
  let refreshRequest = 0;
  let pendingRefresh: Promise<void> | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;
  let terminalNotified = false;

  function stopTimer() {
    if (timer !== undefined) clearTimeout(timer);
    timer = undefined;
  }
  function invalidate() {
    activeHandle = request.start();
    pendingRefresh = null;
    eventStream.invalidate();
    logStream.invalidate();
    loading.value = false;
    stopTimer();
  }
  const current = (version: number) => request.isCurrent(version) && opened.value;
  const canRead = () => opened.value && visible.value && !!taskId.value;
  const context = {
    taskId,
    runId,
    canRead,
    version: () => activeHandle.generation,
    current,
    signal: () => activeHandle.signal,
  };
  const eventStream = useTaskEventStream(api, context);
  const logStream = useTaskLogStream(api, { ...context, stepFilter, tab });
  const { events, eventsError, eventsLoading, eventsMode, eventsEarlier, eventsMore, loadEvents } =
    eventStream;
  const {
    logs,
    logsError,
    logsLoading,
    logsMode,
    logsEarlier,
    logsMore,
    logsAvailable,
    logStartCursor,
    logSize,
    logUnavailableReason,
    logSearch,
    searchLogs,
    loadLogs,
  } = logStream;
  function schedule() {
    stopTimer();
    if (canRead() && (!task.value || isActive(task.value)))
      timer = setTimeout(() => void requestRefresh(true), 2000);
  }
  function clearRun() {
    eventStream.clearRun();
    logStream.clearRun();
    progress.value = null;
    progressError.value = '';
  }

  async function refreshProgress(version: number) {
    if (!taskId.value || !runId.value) return;
    try {
      const result = await api.progress(taskId.value, runId.value, activeHandle.signal);
      if (!current(version)) return;
      progress.value = result.progress;
      progressError.value = '';
    } catch (cause) {
      if (current(version)) progressError.value = message(cause);
    }
  }

  function refresh() {
    return requestRefresh(false);
  }
  function requestRefresh(automatic: boolean) {
    if (!canRead() || !taskId.value) return Promise.resolve();
    // 自动轮询保留界面状态；手动刷新可等待同一请求并显示加载反馈。
    if (!automatic || !task.value) loading.value = true;
    if (pendingRefresh) return pendingRefresh;
    const version = activeHandle.generation;
    const request = ++refreshRequest;
    pendingRefresh = readDetail(version, request, automatic).finally(() => {
      if (current(version) && request === refreshRequest) {
        pendingRefresh = null;
        loading.value = false;
        schedule();
      }
    });
    return pendingRefresh;
  }

  async function readDetail(version: number, request: number, automatic: boolean) {
    if (!taskId.value) return;
    stopTimer();
    try {
      const result = await api.detail(taskId.value, activeHandle.signal);
      if (!current(version) || request !== refreshRequest) return;
      task.value = result.task;
      const available = result.task.runs || [];
      if (runId.value && !available.some((run) => sameTaskId(run.id, runId.value))) {
        // 明确请求的历史 Run 不可用时不能代换成另一轮结果。
        clearRun();
        error.value = `所选运行 #${runId.value} 不存在或已不可用，请选择其他运行。`;
        return;
      }
      const desired = runId.value || result.task.last_run_id || available.at(-1)?.id || null;
      const next = available.some((run) => sameTaskId(run.id, desired))
        ? desired
        : available.at(-1)?.id || null;
      if (next !== runId.value) {
        clearRun();
        runId.value = next;
      }
      error.value = '';
      if (runId.value) {
        const eventsSilent = automatic && sameTaskId(eventStream.loadedRun(), runId.value);
        const logsSilent = automatic && sameTaskId(logStream.loadedRun(), runId.value);
        await Promise.allSettled([
          refreshProgress(version),
          loadEvents('incremental', eventsSilent),
          ...(tab.value === 'logs' ? [loadLogs('incremental', logsSilent)] : []),
        ]);
      }
      if (!current(version)) return;
      if (!isActive(result.task) && !terminalNotified) {
        terminalNotified = true;
        onTerminal();
      }
    } catch (cause) {
      if (current(version)) error.value = message(cause);
    }
  }

  function open(id: TaskId, desiredRun?: TaskId | null, filter?: string | null) {
    invalidate();
    opened.value = true;
    taskId.value = normalizeTaskId(id);
    runId.value = optionalTaskId(desiredRun);
    task.value = null;
    error.value = '';
    tab.value = 'events';
    logSearch.value = '';
    stepFilter.value = filter || null;
    terminalNotified = false;
    clearRun();
    return refresh();
  }
  function close() {
    opened.value = false;
    invalidate();
  }
  function selectRun(id: TaskId) {
    id = normalizeTaskId(id);
    if (sameTaskId(id, runId.value)) return;
    invalidate();
    runId.value = id;
    stepFilter.value = null;
    clearRun();
    return refresh();
  }
  function selectTab(value: DetailTab) {
    tab.value = value;
    if (value === 'logs') return loadLogs();
  }
  function setVisible(value: boolean) {
    if (visible.value === value) return;
    visible.value = value;
    if (!value) invalidate();
    else if (opened.value) void requestRefresh(true);
  }
  onScopeDispose(close);
  return {
    opened,
    taskId,
    runId,
    task,
    runs,
    selectedRun,
    progress,
    events,
    logs,
    tab,
    stepFilter,
    error,
    progressError,
    eventsError,
    logsError,
    loading,
    eventsLoading,
    logsLoading,
    eventsMode,
    logsMode,
    eventsEarlier,
    eventsMore,
    logsEarlier,
    logsMore,
    logsAvailable,
    logStartCursor,
    logSize,
    logUnavailableReason,
    logSearch,
    searchLogs,
    open,
    close,
    selectRun,
    selectTab,
    setVisible,
    refresh,
    loadEvents,
    loadLogs,
  };
}
