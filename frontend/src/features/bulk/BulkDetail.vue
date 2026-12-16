<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue';
import type { BulkDetailDependencies, BulkNavigation } from './contracts';
import { ensureDiagnosticLabels } from '../../shared/diagnosticLabels';
import { label, operationKey } from './bulkDetailPresentation';
import {
  buildDetailFilterChips,
  bulkRetryOptions,
  bulkTargetFilters,
  focusIfVisible,
} from './bulkDetailTypes';
import { useBulkDetail } from './useBulkDetail';
import CursorPagination from '../../components/CursorPagination.vue';
import BulkTargets from './BulkTargets.vue';
import BulkDetailOverview from './BulkDetailOverview.vue';
import BulkDetailTargetBar from './BulkDetailTargetBar.vue';
import BulkDetailReportPane from './BulkDetailReportPane.vue';
import BulkDetailConfirmDialog from './BulkDetailConfirmDialog.vue';

const props = withDefaults(
  defineProps<{
    navigation: BulkNavigation;
    deps: BulkDetailDependencies;
    visible?: boolean;
    reportOverlay?: boolean;
  }>(),
  { visible: undefined, reportOverlay: false },
);
const emit = defineEmits<{ reportClose: []; openDetail: [batchId: string] }>();

const state = useBulkDetail(
  () => props.navigation,
  props.deps,
  props.visible ?? props.navigation.view === 'detail',
);
const {
  navigation: activeNav,
  targetQuery,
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
const targetTable = ref<InstanceType<typeof BulkTargets> | null>(null);
const retryChoice = ref('failed');
const ownerVisible = ref(props.visible ?? props.navigation.view === 'detail');
if (ownerVisible.value) void ensureDiagnosticLabels().catch(() => {});

const inlineReportActive = computed(
  () => reportOpen.value && !props.reportOverlay && hasReport.value && activeNav.value.view === 'detail',
);
const reportDialogOpen = computed(
  () => props.reportOverlay && reportOpen.value && ownerVisible.value && activeNav.value.view === 'detail',
);

const filters = bulkTargetFilters;

const filterChips = computed(() =>
  buildDetailFilterChips(activeNav.value.result_state, targetQuery.value, label),
);

const retryOptions = bulkRetryOptions;

let confirmationTrigger: HTMLElement | null = null;
async function retry(choice: string, event: Event) {
  confirmationTrigger = event.currentTarget as HTMLElement;
  await state.retry(choice);
}
async function control(action: string, event: Event) {
  confirmationTrigger = event.currentTarget as HTMLElement;
  await state.control(action);
}
function removeChip(key: string) {
  if (key === 'q') state.setTargetQuery('');
  else void state.setFilter('');
}
function restoreFocus(event: Event) {
  event.preventDefault();
  const trigger = confirmationTrigger;
  confirmationTrigger = null;
  void nextTick(() => focusIfVisible(trigger));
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
  (value) => value !== undefined && setVisible(value),
  { flush: 'sync' },
);
watch(
  () => [
    activeNav.value.batch_id,
    activeNav.value.round_id,
    activeNav.value.result_state,
    activeNav.value.cursor,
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
      :result-state="activeNav.result_state"
      :paused="paused"
      :ended="ended"
      :counts="counts"
      :unsuccessful-count="state.retryCount('unsuccessful')"
      :format-date-time="deps.callbacks.formatDateTime"
      :control-disabled="state.controlDisabled"
      @set-round="state.setRound"
      @more-rounds="state.moreRounds"
      @copy-batch="state.copyBatch"
      @control="control"
      @filter-state="state.setFilter"
    />
    <div v-if="detail && !reportOverlay" class="bulk-detail-tabs-bar">
      <div class="bulk-seg-tabs" role="tablist" aria-label="批次详情视图">
        <button
          id="bulkDetailTabTargets"
          type="button"
          role="tab"
          class="bulk-seg-tab"
          :class="{ 'is-active': !inlineReportActive }"
          :aria-selected="!inlineReportActive"
          data-bulk-action="view-targets"
          @click="state.closeReport()"
        >
          账号明细
        </button>
        <button
          v-if="hasReport"
          id="bulkDetailTabReport"
          type="button"
          role="tab"
          class="bulk-seg-tab"
          :class="{ 'is-active': inlineReportActive }"
          :aria-selected="inlineReportActive"
          data-bulk-action="view-report"
          @click="showReport()"
        >
          执行报告
        </button>
      </div>
    </div>
    <BulkDetailReportPane
      :inline-active="inlineReportActive"
      :dialog-open="reportDialogOpen"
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
      @open-detail="emit('openDetail', $event)"
    />
    <section v-show="!inlineReportActive" class="bulk-card bulk-results-card">
      <BulkDetailTargetBar
        v-model:retry-choice="retryChoice"
        :target-query="targetQuery"
        :result-state="activeNav.result_state || ''"
        :filters="filters"
        :counts="counts"
        :total-count="detail?.target_count"
        :page-count="targets?.items.length || 0"
        :selected-count="selected.size"
        :writing="writing"
        :has-confirm="!!confirmation"
        :retry-options="retryOptions"
        :retry-count="state.retryCount"
        :filter-chips="filterChips"
        @search="state.setTargetQuery"
        @filter-state="state.setFilter"
        @remove-chip="removeChip"
        @clear-selection="state.clearSelection"
        @retry="retry"
      />
      <p v-if="pendingRound" class="bulk-notice" role="status">新轮次 #{{ pendingRound }} 正在准备名单。</p>
      <BulkTargets
        ref="targetTable"
        :scope="
          [
            activeNav.batch_id,
            activeNav.round_id,
            activeNav.result_state,
            targetQuery,
            activeNav.cursor,
          ].join(':')
        "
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
    <BulkDetailConfirmDialog
      :confirmation="confirmation"
      @cancel="state.cancelConfirmation"
      @confirm="state.confirm"
      @close-auto-focus="restoreFocus"
    />
  </div>
</template>
