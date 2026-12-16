<script setup lang="ts">
import type { BulkRecord } from './contracts';
import { operationLabel } from './bulkDetailPresentation';
import BulkReportView from './BulkReportView.vue';
import BulkDetailReportDialog from './BulkDetailReportDialog.vue';

defineProps<{
  inlineActive: boolean;
  dialogOpen: boolean;
  reportOpen: boolean;
  canRestoreFocus: boolean;
  operationKey: string;
  batchName: string;
  batchId?: string;
  roundId?: string;
  report: BulkRecord | null;
  reportError: string;
  reportLoading: boolean;
  formatDateTime: (value: unknown) => string;
}>();

const emit = defineEmits<{
  close: [];
  refresh: [];
  openDetail: [batchId: string];
}>();
</script>
<template>
  <section
    v-if="inlineActive"
    class="bulk-card bulk-report-inline"
    role="tabpanel"
    aria-labelledby="bulkDetailTabReport"
  >
    <div class="bulk-report-inline-bar">
      <span class="bulk-muted">{{ operationLabel(operationKey) }} · 汇总报告</span>
      <button
        type="button"
        class="ui-button"
        data-bulk-action="report-refresh"
        :disabled="reportLoading"
        @click="emit('refresh')"
      >
        {{ reportLoading ? '刷新中…' : '刷新报告' }}
      </button>
    </div>
    <div
      data-bulk-plan-report
      class="bulk-report-inline-body"
      role="region"
      aria-label="批次报告"
      :aria-busy="reportLoading"
    >
      <BulkReportView
        :operation-key="operationKey"
        :report="report"
        :error="reportError ? '读取报告失败：' + reportError : ''"
        :format-date-time="formatDateTime"
        :on-retry="() => emit('refresh')"
        :loading="reportLoading"
      />
    </div>
  </section>
  <BulkDetailReportDialog
    :open="dialogOpen"
    :report-open="reportOpen"
    :can-restore-focus="canRestoreFocus"
    :operation-key="operationKey"
    :batch-name="batchName"
    :batch-id="batchId"
    :round-id="roundId"
    :report="report"
    :report-error="reportError"
    :report-loading="reportLoading"
    :format-date-time="formatDateTime"
    @close="emit('close')"
    @refresh="emit('refresh')"
    @open-detail="emit('openDetail', $event)"
  />
</template>
