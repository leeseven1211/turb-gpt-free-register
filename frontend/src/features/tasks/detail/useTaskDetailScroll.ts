import { nextTick, ref, watch, type Ref } from 'vue';
import type { TaskId } from '../../../api/tasks';
import type { DetailTab, TaskEvent, TaskLog } from './model';

export function useTaskDetailScroll(options: {
  dialog: Ref<HTMLDialogElement | undefined>;
  tab: Ref<DetailTab>;
  taskId: Ref<TaskId | null>;
  runId: Ref<TaskId | null>;
  stepFilter: Ref<string | null>;
  logSearch: Ref<string>;
  events: Ref<TaskEvent[]>;
  logs: Ref<TaskLog[]>;
  loadEvents: (mode: 'tail' | 'start' | 'next') => Promise<void> | undefined;
  loadLogs: (mode: 'tail' | 'start' | 'next' | 'previous') => Promise<void> | undefined;
}) {
  const scroller = ref<HTMLElement>();
  const newItems = ref(0);
  let changingWindow = false;
  let windowRequest = 0;

  const windowContext = () =>
    JSON.stringify([
      options.taskId.value,
      options.runId.value,
      options.tab.value,
      options.stepFilter.value,
      options.logSearch.value,
    ]);

  function cancelWindow() {
    windowRequest += 1;
    changingWindow = false;
  }

  function resetNewItems() {
    newItems.value = 0;
  }

  function scrollToTop() {
    if (scroller.value) scroller.value.scrollTop = 0;
  }

  function scrollLatest() {
    if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight;
    newItems.value = 0;
  }

  async function loadWindow(mode: 'tail' | 'start' | 'next' | 'previous') {
    const request = ++windowRequest;
    const context = windowContext();
    changingWindow = true;
    const height = scroller.value?.scrollHeight || 0;
    const top = scroller.value?.scrollTop || 0;
    if (options.tab.value === 'events' && mode !== 'previous') await options.loadEvents(mode);
    else await options.loadLogs(mode);
    await nextTick();
    if (request !== windowRequest || context !== windowContext()) return;
    if (scroller.value && mode === 'previous')
      scroller.value.scrollTop = top + scroller.value.scrollHeight - height;
    else if (scroller.value && mode !== 'next')
      scroller.value.scrollTop = mode === 'tail' ? scroller.value.scrollHeight : 0;
    newItems.value = 0;
    changingWindow = false;
  }

  function scrollFromHeader(event: WheelEvent) {
    const panel = scroller.value;
    // 矮屏允许整个详情滚动，标题区滚轮交给外层，保证底部控件可达。
    if (options.dialog.value && options.dialog.value.scrollHeight > options.dialog.value.clientHeight + 1)
      return;
    if (
      event.defaultPrevented ||
      (event.target instanceof Element && event.target.closest('.tc-step-dialog'))
    )
      return;
    if (!panel || event.ctrlKey || event.shiftKey || panel.contains(event.target as Node) || !event.deltaY)
      return;
    if (panel.scrollHeight <= panel.clientHeight) return;
    event.preventDefault();
    panel.scrollTop +=
      event.deltaY * (event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? panel.clientHeight : 1);
  }

  watch([options.events, options.logs], async ([nextEvents, nextLogs], [oldEvents, oldLogs]) => {
    if (changingWindow) return;
    const panel = scroller.value;
    const atEnd = !panel || panel.scrollTop + panel.clientHeight >= panel.scrollHeight - 40;
    const added =
      options.tab.value === 'events'
        ? nextEvents.length - oldEvents.length
        : options.tab.value === 'logs'
          ? nextLogs.length - oldLogs.length
          : 0;
    if (added <= 0) return;
    await nextTick();
    if (atEnd) scrollLatest();
    else newItems.value += added;
  });

  watch([options.taskId, options.runId, options.tab, options.stepFilter, options.logSearch], () => {
    cancelWindow();
  });

  watch(options.stepFilter, () => {
    newItems.value = 0;
    scrollToTop();
  });

  return {
    scroller,
    newItems,
    cancelWindow,
    resetNewItems,
    scrollToTop,
    scrollLatest,
    loadWindow,
    scrollFromHeader,
  };
}
