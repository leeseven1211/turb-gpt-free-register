<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import type { BulkDetailDependencies, BulkNavigation } from './contracts';
import { ensureDiagnosticLabels } from '../../shared/diagnosticLabels';
import { label, number, operationKey } from './bulkDetailPresentation';
import { useBulkDetail } from './useBulkDetail';
import CursorPagination from '../../components/CursorPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import BulkTargets from './BulkTargets.vue';
import BulkDetailOverview from './BulkDetailOverview.vue';
import BulkDetailReportDialog from './BulkDetailReportDialog.vue';
import BulkDetailConfirmDialog from './BulkDetailConfirmDialog.vue';
const props = withDefaults(
  defineProps<{ navigation: BulkNavigation; deps: BulkDetailDependencies; visible?: boolean }>(),
  { visible: undefined },
);
const emit = defineEmits<{ reportClose: [] }>();
const state = useBulkDetail(
  () => props.navigation,
  props.deps,
  props.visible ?? props.navigation.view === 'detail',
);
const {
  navigation: activeNav,
  detail,
  targets,
  report,
  reportOpen,
  rounds,
  roundsCursor,
  selected,
  pendingRound,
  loading,
  targetsLoading,
  reportLoading,
  roundsLoading,
  writing,
  error,
  targetError,
  reportError,
  confirmation,
  counts,
  ended,
  paused,
  hasReport,
  hasPrevious,
  nextCursor,
} = state;
const batchName = computed(() => String(detail.value?.name || detail.value?.title || '批次详情'));
const targetTable = ref<InstanceType<typeof BulkTargets> | null>(null),
  retryChoice = ref('failed');
const ownerVisible = ref(props.visible ?? props.navigation.view === 'detail');
if (ownerVisible.value) void ensureDiagnosticLabels().catch(() => {});
const reportDialogOpen = computed(
  () => reportOpen.value && ownerVisible.value && activeNav.value.view === 'detail',
);
const filters = [
  'running',
  'queued',
  'success',
  'failed',
  'partial_success',
  'pending_submit',
  'waiting_account',
  'waiting',
  'not_executed',
  'cancelled',
];
const filterChips = computed(() =>
  activeNav.value.result_state
    ? [
        {
          key: 'result_state',
          label: `结果状态：${label(activeNav.value.result_state)}`,
          title: `结果状态：${label(activeNav.value.result_state)}`,
          removeLabel: '清除结果状态筛选',
        },
      ]
    : [],
);
const retryOptions = [
  ['failed', '失败'],
  ['partial_success', '部分成功'],
  ['not_executed', '未执行'],
  ['cancelled', '已取消'],
  ['unsuccessful', '全部未成功'],
];
let confirmationTrigger: HTMLElement | null = null;
function rememberTrigger(event: Event) {
  confirmationTrigger = event.currentTarget as HTMLElement;
}
async function retry(choice: string, event: Event) {
  rememberTrigger(event);
  await state.retry(choice);
}
async function control(action: string, event: Event) {
  rememberTrigger(event);
  await state.control(action);
}
function restoreFocus(event: Event) {
  event.preventDefault();
  const trigger = confirmationTrigger;
  confirmationTrigger = null;
  void nextTick(() => {
    if (trigger?.isConnected && !trigger.hasAttribute('disabled') && !trigger.closest('[hidden],[inert]')) {
      let node: HTMLElement | null = trigger;
      while (node) {
        if (getComputedStyle(node).display === 'none' || getComputedStyle(node).visibility === 'hidden')
          return;
        node = node.parentElement;
      }
      trigger.focus({ preventScroll: true });
    }
  });
}
function showReport() {
  return state.openReport();
}
async function closeReport() {
  state.closeReport();
  await nextTick();
  emit('reportClose');
}
function setVisible(visible: boolean) {
  ownerVisible.value = visible;
  if (visible) void ensureDiagnosticLabels().catch(() => {});
  state.setVisible(visible);
  if (!visible) {
    targetTable.value?.close();
    confirmationTrigger = null;
  }
}
watch(
  () => props.visible,
  (value) => {
    if (value !== undefined) setVisible(value);
  },
  { flush: 'sync' },
);
watch(
  () => [
    activeNav.value.batch_id,
    activeNav.value.round_id,
    activeNav.value.result_state,
    activeNav.value.view,
  ],
  () => {
    targetTable.value?.close();
    confirmationTrigger = null;
  },
);
defineExpose({
  batchName,
  error,
  refresh: state.refresh,
  showReport,
  setVisible,
  needsRefresh: state.needsPolling,
});
</script>
<template>
  <div class="bulk-detail-owner" :aria-busy="loading">
    <p v-if="error" class="bulk-error" role="alert">
      {{ error }} <button type="button" class="bulk-link" @click="state.refresh(true)">重试读取批次</button>
    </p>
    <BulkDetailOverview
      v-if="detail"
      :detail="detail"
      :rounds="rounds"
      :rounds-cursor="roundsCursor"
      :rounds-loading="roundsLoading"
      :round-id="activeNav.round_id"
      :paused="paused"
      :ended="ended"
      :has-report="hasReport"
      :counts="counts"
      :unsuccessful-count="state.retryCount('unsuccessful')"
      :format-date-time="deps.callbacks.formatDateTime"
      :control-disabled="state.controlDisabled"
      @set-round="state.setRound"
      @more-rounds="state.moreRounds"
      @show-report="showReport"
      @copy-batch="state.copyBatch"
      @control="control"
    />
    <section class="bulk-card bulk-results-card">
      <div class="bulk-results-heading">
        <h3>
          账号明细 <span>{{ selected.size ? '已选 ' + selected.size + ' 个（可跨页）' : '' }}</span><button
            type="button"
            class="bulk-link"
            :disabled="!selected.size"
            @click="state.clearSelection"
          >
            清空选择
          </button>
        </h3>
        <div class="bulk-retry-toolbar">
          <select v-model="retryChoice" aria-label="重跑范围">
            <option v-for="[value, title] in retryOptions" :key="value" :value="value">
              {{ title }}
            </option></select
          ><button
            type="button"
            class="jobs-tb-btn jobs-tb-btn--primary"
            data-bulk-action="retry"
            :disabled="writing || !!confirmation || !state.retryCount(retryChoice)"
            @click="retry(retryChoice, $event)"
          >
            重跑{{ retryOptions.find((option) => option[0] === retryChoice)?.[1] }} ({{
              state.retryCount(retryChoice)
            }})</button
          ><button
            type="button"
            class="jobs-tb-btn"
            data-bulk-action="retry-selected"
            :disabled="writing || !!confirmation || !selected.size"
            @click="retry('selected', $event)"
          >
            重跑勾选{{ selected.size ? ' (' + selected.size + ')' : '' }}
          </button>
        </div>
      </div>
      <p v-if="pendingRound" class="bulk-notice" role="status">新轮次 #{{ pendingRound }} 正在准备名单。</p>
      <div class="bulk-target-count-row" data-bulk-target-count-row>
        <span class="bulk-target-count" role="status"
          >共 {{ number(detail?.target_count) }} 个账号 · 当前页 {{ targets?.items.length || 0 }} 个</span
        ><ListFilterSummary :items="filterChips" @remove="state.setFilter('')" />
      </div>
      <BulkTargets
        ref="targetTable"
        :scope="[activeNav.batch_id, activeNav.round_id, activeNav.result_state, activeNav.cursor].join(':')"
        :items="targets?.items || []"
        :selected="selected"
        :loading="targetsLoading || (loading && !detail)"
        :error="targetError"
        :result-state="activeNav.result_state || ''"
        :result-counts="counts"
        :result-total="detail?.target_count"
        :result-states="filters"
        :open-task="deps.callbacks.openTask"
        @filter="state.setFilter"
        @toggle="state.toggleTarget"
        @select-page="state.selectPage"
        @retry="state.loadTargets"
      />
      <CursorPagination
        :has-previous="hasPrevious"
        :next-cursor="nextCursor"
        :item-count="targets?.items.length || 0"
        :has-cursor="!!activeNav.cursor"
        :busy="targetsLoading"
        label="账号明细分页"
        @next="state.next"
        @previous="state.previous"
        @first="state.first"
      />
    </section>
    <BulkDetailReportDialog
      :open="reportDialogOpen"
      :report-open="reportOpen"
      :can-restore-focus="ownerVisible && activeNav.view === 'detail'"
      :operation-key="operationKey(detail)"
      :batch-name="batchName"
      :batch-id="activeNav.batch_id"
      :round-id="activeNav.round_id"
      :report="report"
      :report-error="reportError"
      :report-loading="reportLoading"
      :format-date-time="deps.callbacks.formatDateTime"
      @close="closeReport"
      @refresh="state.refreshReport(true)"
    />
    <BulkDetailConfirmDialog
      :confirmation="confirmation"
      @cancel="state.cancelConfirmation"
      @confirm="state.confirm"
      @close-auto-focus="restoreFocus"
    />
  </div>
</template>
<style scoped src="./bulk-detail.css"></style>
