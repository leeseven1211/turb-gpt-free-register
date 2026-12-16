import { ref, shallowRef } from 'vue';
import type { tasksApi, TaskId } from '../../../api/tasks';
import { mergeEvents, type TaskEvent, type WindowMode } from './model';
import { detailReadMessage as message, type DetailReadContext, type EventReadMode } from './readContext';

export function useTaskEventStream(api: Pick<typeof tasksApi, 'events'>, context: DetailReadContext) {
  const { taskId, runId } = context;
  const events = shallowRef<TaskEvent[]>([]);
  const eventsError = ref('');
  const eventsLoading = ref(false);
  const eventCursor = ref<TaskId | null>(null);
  const eventsMode = ref<WindowMode>('tail');
  const eventsEarlier = ref(false);
  const eventsMore = ref(false);
  let eventRequest = 0;
  let eventReadPending = false;
  let eventReadSilent = false;
  let pendingEvents: Promise<void> | null = null;
  let eventsLoadedRun: TaskId | null = null;

  function invalidate() {
    eventReadPending = eventReadSilent = false;
    pendingEvents = null;
    eventsLoading.value = false;
  }
  function clearRun() {
    eventRequest += 1;
    invalidate();
    eventsLoadedRun = null;
    eventsError.value = '';
    events.value = [];
    eventCursor.value = null;
    eventsEarlier.value = eventsMore.value = false;
    eventsMode.value = 'tail';
  }

  function loadEvents(mode: EventReadMode = 'incremental', silent = false): Promise<void> | undefined {
    if (!context.canRead() || !runId.value || !taskId.value) return;
    if (mode === 'incremental' && eventReadPending) {
      if (!eventReadSilent) return;
      if (!silent) eventsLoading.value = true;
      return pendingEvents || Promise.resolve();
    }
    if (mode === 'incremental' && eventsMode.value === 'start' && eventsMore.value) return;
    if (mode === 'next' && !eventsMore.value) return;
    const version = context.version();
    const request = ++eventRequest;
    const first = mode === 'tail' || mode === 'start' || eventCursor.value === null;
    const query = {
      limit: 500,
      ...(mode === 'start'
        ? { after_id: 0 }
        : mode !== 'tail' && eventCursor.value !== null
          ? { after_id: eventCursor.value }
          : {}),
    };
    eventReadPending = true;
    eventReadSilent = silent;
    if (!silent) eventsLoading.value = true;
    pendingEvents = (async () => {
      try {
        const result = await api.events(taskId.value!, runId.value!, query, context.signal());
        if (!context.current(version) || request !== eventRequest) return;
        events.value = first ? result.items : mergeEvents(events.value, result.items);
        eventCursor.value = result.next_after_id;
        eventsLoadedRun = runId.value;
        if (mode === 'tail' || mode === 'start') eventsMode.value = mode;
        // 最近页的 has_more 指向更早历史，不能拿 forward cursor 继续翻它。
        if (first && eventsMode.value === 'tail') {
          eventsEarlier.value = result.has_more;
          eventsMore.value = false;
        } else {
          eventsMore.value = result.has_more;
          if (eventsMode.value === 'start') eventsEarlier.value = false;
        }
        eventsError.value = '';
      } catch (cause) {
        if (context.current(version) && request === eventRequest) eventsError.value = message(cause);
      } finally {
        if (context.current(version) && request === eventRequest) {
          eventReadPending = false;
          eventReadSilent = false;
          pendingEvents = null;
          eventsLoading.value = false;
        }
      }
    })();
    return pendingEvents;
  }

  return {
    events,
    eventsError,
    eventsLoading,
    eventsMode,
    eventsEarlier,
    eventsMore,
    loadEvents,
    invalidate,
    clearRun,
    loadedRun: () => eventsLoadedRun,
  };
}
