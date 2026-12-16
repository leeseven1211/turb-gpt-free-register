<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { admissionText, formatDateTime } from '../presentation';
import { object, type DetailTab } from './model';
import { sameTaskId, type TaskId } from '../../../api/taskIds';
import { useVisibilityGate } from '../../../shared/useVisibilityGate';
import { ensureDiagnosticLabels } from '../../../shared/diagnosticLabels';
import { useTaskDetail } from './useTaskDetail';
import { useTaskDetailNavigation } from './useTaskDetailNavigation';
import { teamWaitPresentation } from '../teamWaitPresentation';
import { useTaskDetailScroll } from './useTaskDetailScroll';
import TaskDetailNavigation from './TaskDetailNavigation.vue';
import TaskDetailHeader from './TaskDetailHeader.vue';
import TaskDetailToolbar from './TaskDetailToolbar.vue';
import TaskDetailEventsPanel from './TaskDetailEventsPanel.vue';
import TaskDetailLogsPanel from './TaskDetailLogsPanel.vue';
import TaskDetailArtifactsPanel from './TaskDetailArtifactsPanel.vue';
import TaskProgress from './TaskProgress.vue';
import TaskFailure from './TaskFailure.vue';
import './detail.css';

const emit = defineEmits<{ close: []; refresh: [] }>();
const detail = useTaskDetail(undefined, () => emit('refresh'));
const {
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
} = detail;
const navigation = useTaskDetailNavigation(detail);
const { returnLocation } = navigation;
const dialog = ref<HTMLDialogElement>();
const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const steps = computed(() => progress.value?.main_steps || []);
const runSummary = computed(() => (runId.value ? selectedRun.value : task.value));
const waitDisplay = computed(() =>
  teamWaitPresentation({
    source_system: task.value?.source_system,
    task_type: task.value?.task_type,
    account_id: task.value?.account_id,
    ...runSummary.value,
  }),
);
const waitNotice = computed(
  () =>
    waitDisplay.value?.label ||
    (runSummary.value?.status === 'queued' ? admissionText(runSummary.value) : ''),
);
const target = computed(
  () =>
    task.value?.email_snapshot ||
    task.value?.email ||
    (task.value?.account_id ? `账号 #${task.value.account_id}` : task.value?.target_id || '执行记录与诊断'),
);
const resources = computed(() =>
  (task.value?.resources || []).filter((item) => !runId.value || sameTaskId(item.run_id, runId.value)),
);
const pause = computed(() => object(selectedRun.value?.debug_pause || progress.value?.debug_pause));
let returnFocus: HTMLElement | null = null;
const {
  scroller,
  newItems,
  cancelWindow,
  resetNewItems,
  scrollToTop,
  scrollLatest,
  loadWindow,
  scrollFromHeader,
} = useTaskDetailScroll({
  dialog,
  tab,
  taskId,
  runId,
  stepFilter,
  logSearch,
  events,
  logs,
  loadEvents: detail.loadEvents,
  loadLogs: detail.loadLogs,
});

function finishClose() {
  if (!opened.value) return;
  cancelWindow();
  detail.close();
  navigation.reset();
  if (returnFocus?.isConnected) returnFocus.focus({ preventScroll: true });
  returnFocus = null;
  emit('close');
}
function close() {
  dialog.value?.close();
  finishClose();
}
async function open(id: TaskId, desiredRun?: TaskId | null, filter?: string | null) {
  navigation.reset();
  return show(id, desiredRun, filter);
}
function openChild(id: TaskId, desiredRun?: TaskId | null) {
  navigation.rememberCurrent();
  return show(id, desiredRun);
}
function returnToMain() {
  const location = returnLocation.value;
  if (!location?.runId) return;
  navigation.reset();
  return show(location.taskId, location.runId, location.filter);
}
async function show(id: TaskId, desiredRun?: TaskId | null, filter?: string | null) {
  void ensureDiagnosticLabels().catch(() => {});
  if (!opened.value)
    returnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;
  resetNewItems();
  detail.setVisible(!document.hidden);
  const pending = detail.open(id, desiredRun, filter);
  await nextTick();
  if (!dialog.value?.open && opened.value) dialog.value?.showModal();
  return pending;
}
function setVisible(value: boolean) {
  if (!value) cancelWindow();
  detail.setVisible(value);
}
function selectRun(event: Event) {
  resetNewItems();
  void detail.selectRun((event.target as HTMLSelectElement).value);
}
async function selectTab(value: DetailTab) {
  resetNewItems();
  await detail.selectTab(value);
  await nextTick();
  scrollToTop();
}
const browserVisible = useVisibilityGate(() => true);
watch(browserVisible, (active) => setVisible(active), { flush: 'sync' });
onMounted(() => {
  setVisible(browserVisible.value);
});
onBeforeUnmount(() => {
  cancelWindow();
  dialog.value?.close();
});
defineExpose({ open, close, setVisible });
</script>

<template>
  <Teleport to="body">
    <dialog
      ref="dialog"
      class="tc-detail-dialog"
      aria-labelledby="tc-detail-title"
      @cancel.prevent="close"
      @close="finishClose"
      @wheel="scrollFromHeader"
    >
      <TaskDetailHeader
        :task-id="taskId"
        :task="task"
        :target="target"
        :run-summary="runSummary"
        :run-id="runId"
        :runs="runs"
        :selected-run="selectedRun"
        :loading="loading"
        @refresh="detail.refresh"
        @close="close"
        @select-run="selectRun"
      />
      <TaskDetailNavigation :location="returnLocation" @return="returnToMain" />
      <div v-if="error" class="tc-detail-error" role="alert">
        读取任务失败：{{ error }}<span v-if="task">。保留上次已读取的记录。</span
        ><button type="button" :disabled="loading" @click="detail.refresh">重试</button>
      </div>
      <div v-if="loading && !task" class="tc-detail-empty" role="status">正在读取任务详情…</div>
      <template v-if="task">
        <p v-if="waitNotice && pause.state !== 'paused'" class="tc-detail-notice">{{ waitNotice }}</p>
        <p v-if="pause.state === 'paused'" class="tc-detail-notice">
          调试暂停，等待结束调试。<template v-if="pause.hold_until"
            >保留至 {{ formatDateTime(pause.hold_until) }}。</template
          >
        </p>
        <TaskFailure
          v-if="!progress"
          :execution="runSummary"
          :status="runSummary?.status"
          @child="openChild"
        />
        <TaskProgress
          :progress="progress"
          :task-type="task?.task_type"
          :wait-label="waitDisplay?.label"
          :execution="runSummary"
          :filter="stepFilter"
          :active="opened"
          :context="`${taskId}:${runId}`"
          @filter="(value) => (stepFilter = value)"
          @child="openChild"
        />
        <p v-if="progressError" class="tc-detail-error" role="status">
          进度读取失败：{{ progressError }}<template v-if="progress">；保留上次快照</template>
        </p>
        <TaskDetailToolbar
          :tab="tab"
          :steps="steps"
          :step-filter="stepFilter"
          :events-mode="eventsMode"
          :logs-mode="logsMode"
          :events-loading="eventsLoading"
          :logs-loading="logsLoading"
          :run-id="runId"
          @select-tab="selectTab"
          @clear-filter="stepFilter = null"
          @load-window="loadWindow"
        />
        <div ref="scroller" class="tc-detail-content">
          <TaskDetailEventsPanel
            :active="tab === 'events'"
            :events="events"
            :steps="steps"
            :step-filter="stepFilter"
            :events-error="eventsError"
            :events-loading="eventsLoading"
            :events-earlier="eventsEarlier"
            :events-more="eventsMore"
            @retry="detail.loadEvents()"
            @load-next="loadWindow('next')"
          />
          <TaskDetailLogsPanel
            :active="tab === 'logs'"
            :task-id="taskId"
            :run-id="runId"
            :logs="logs"
            :logs-error="logsError"
            :logs-loading="logsLoading"
            :logs-earlier="logsEarlier"
            :logs-more="logsMore"
            :logs-available="logsAvailable"
            :log-start-cursor="logStartCursor"
            :log-size="logSize"
            :log-unavailable-reason="logUnavailableReason"
            :log-search="logSearch"
            :step-filter="stepFilter"
            @retry="detail.loadLogs()"
            @search="detail.searchLogs"
            @load-window="loadWindow"
          />
          <TaskDetailArtifactsPanel
            :active="tab === 'artifacts'"
            :selected-run="selectedRun"
            :run-summary="runSummary"
            :resources="resources"
          />
        </div>
        <footer class="tc-detail-footer">
          <small>时间按浏览器时区显示 · {{ timezone }}</small
          ><button v-if="newItems && tab !== 'artifacts'" type="button" @click="scrollLatest">
            有 {{ newItems }} 条新记录，回到底部</button
          ><small v-else-if="loading || eventsLoading || logsLoading" role="status">正在同步记录…</small>
        </footer>
      </template>
    </dialog>
  </Teleport>
</template>
