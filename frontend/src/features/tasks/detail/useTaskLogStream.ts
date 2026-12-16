import { ref, shallowRef, watch, type Ref } from 'vue';
import type { tasksApi, TaskId } from '../../../api/tasks';
import type { DetailTab, TaskLog, WindowMode } from './model';
import { detailReadMessage as message, type DetailReadContext, type EventReadMode } from './readContext';

type LogReadMode = EventReadMode | 'previous';
interface LogReadContext extends DetailReadContext {
  stepFilter: Ref<string | null>;
  tab: Ref<DetailTab>;
}

export function useTaskLogStream(api: Pick<typeof tasksApi, 'logs'>, context: LogReadContext) {
  const { taskId, runId, stepFilter, tab } = context;
  const logs = shallowRef<TaskLog[]>([]);
  const logsError = ref('');
  const logsLoading = ref(false);
  const logCursor = ref<number | null>(null);
  const logsMode = ref<WindowMode>('tail');
  const logsEarlier = ref(false);
  const logsMore = ref(false);
  const logsAvailable = ref(true);
  const logStartCursor = ref<number | null>(null);
  const logSize = ref<number | null>(null);
  const logUnavailableReason = ref<string | null>(null);
  const logSearch = ref('');
  let logRequest = 0;
  let logReadPending = false;
  let logReadSilent = false;
  let pendingLogs: Promise<void> | null = null;
  let logsLoadedRun: TaskId | null = null;

  function invalidate() {
    logReadPending = logReadSilent = false;
    pendingLogs = null;
    logsLoading.value = false;
  }
  function clearRun() {
    logRequest += 1;
    invalidate();
    logsLoadedRun = null;
    logsError.value = '';
    logs.value = [];
    logCursor.value = null;
    logsEarlier.value = logsMore.value = false;
    logsMode.value = 'tail';
    logsAvailable.value = true;
    logStartCursor.value = logSize.value = null;
    logUnavailableReason.value = null;
  }

  function loadLogs(mode: LogReadMode = 'incremental', silent = false): Promise<void> | undefined {
    if (!context.canRead() || !runId.value || !taskId.value) return;
    if (mode === 'incremental' && logReadPending) {
      if (!logReadSilent) return;
      if (!silent) logsLoading.value = true;
      return pendingLogs || Promise.resolve();
    }
    if (mode === 'incremental' && logsMore.value) return;
    if (mode === 'previous' && (!logsEarlier.value || logStartCursor.value === null)) return;
    if (mode === 'next' && !logsMore.value) return;
    const version = context.version();
    const request = ++logRequest;
    const first = mode === 'tail' || mode === 'start' || logCursor.value === null;
    const query = {
      limit: 500,
      ...(stepFilter.value ? { stage: stepFilter.value } : {}),
      ...(logSearch.value ? { q: logSearch.value } : {}),
      ...(mode === 'previous'
        ? { before: logStartCursor.value! }
        : mode === 'start'
          ? { cursor: 0 }
          : mode !== 'tail' && logCursor.value !== null
            ? { cursor: logCursor.value }
            : {}),
    };
    logReadPending = true;
    logReadSilent = silent;
    if (!silent) logsLoading.value = true;
    pendingLogs = (async () => {
      try {
        const result = await api.logs(taskId.value!, runId.value!, query, context.signal());
        if (!context.current(version) || request !== logRequest) return;
        logs.value = first
          ? result.items
          : mode === 'previous'
            ? [...result.items, ...logs.value]
            : [...logs.value, ...result.items];
        if (mode !== 'previous') logCursor.value = result.end_cursor ?? result.next_cursor;
        if (first || mode === 'previous')
          logStartCursor.value = result.start_cursor ?? (mode === 'start' ? 0 : null);
        logSize.value = result.size ?? null;
        logUnavailableReason.value = result.unavailable_reason ?? null;
        logsLoadedRun = runId.value;
        if (mode === 'tail' || mode === 'start') logsMode.value = mode;
        if (mode !== 'previous') logsMore.value = result.has_after ?? result.has_more;
        if (first || mode === 'previous')
          logsEarlier.value = result.has_before ?? (logsMode.value === 'tail' && result.available);
        logsAvailable.value = result.available;
        logsError.value = '';
      } catch (cause) {
        if (context.current(version) && request === logRequest) logsError.value = message(cause);
      } finally {
        if (context.current(version) && request === logRequest) {
          logReadPending = false;
          logReadSilent = false;
          pendingLogs = null;
          logsLoading.value = false;
        }
      }
    })();
    return pendingLogs;
  }

  function resetLogWindow() {
    logRequest += 1;
    logReadPending = logReadSilent = false;
    pendingLogs = null;
    logsLoading.value = false;
    logs.value = [];
    logCursor.value = logStartCursor.value = null;
    logsEarlier.value = logsMore.value = false;
    logsLoadedRun = null;
  }
  function searchLogs(value: string) {
    logSearch.value = value.trim();
    resetLogWindow();
    return loadLogs('tail');
  }
  watch(stepFilter, () => {
    resetLogWindow();
    if (tab.value === 'logs' && context.canRead()) void loadLogs('tail');
  });

  return {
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
    invalidate,
    clearRun,
    loadedRun: () => logsLoadedRun,
  };
}
