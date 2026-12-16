<script setup lang="ts">
import { ref } from 'vue';
import type { BulkRecord } from './contracts';
import { operationLabel } from './bulkDetailPresentation';
import { useNativeDialog } from '../../shared/useNativeDialog';
import BulkReportView from './BulkReportView.vue';

const props = defineProps<{
  open: boolean;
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

const reportDialog = ref<HTMLDialogElement>();

useNativeDialog(
  reportDialog,
  () => props.open,
  () => props.canRestoreFocus,
);

function reportBackdropClick(event: MouseEvent) {
  const dialog = reportDialog.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  )
    emit('close');
}
</script>
<template>
  <Teleport to="body">
    <dialog
      ref="reportDialog"
      class="bulk-page bulk-report-dialog"
      data-bulk-report-dialog
      aria-labelledby="bulkReportDialogTitle"
      aria-describedby="bulkReportDialogDescription"
      @cancel.prevent="emit('close')"
      @click="reportBackdropClick"
    >
      <header class="bulk-report-dialog-heading">
        <div>
          <h2 id="bulkReportDialogTitle">{{ operationLabel(operationKey) }}报告</h2>
          <p id="bulkReportDialogDescription">
            {{ batchName }} · 批次 #{{ batchId }} · {{ roundId ? '所选轮次' : '当前结果' }}
          </p>
        </div>
        <div class="bulk-actions">
          <button
            v-if="batchId"
            type="button"
            class="ui-button"
            data-bulk-report-open-detail
            @click="emit('openDetail', batchId)"
          >
            进入批次详情
          </button>
          <button
            type="button"
            class="ui-button"
            :disabled="reportLoading"
            data-bulk-action="report-refresh"
            @click="emit('refresh')"
          >
            {{ reportLoading ? '刷新中…' : '刷新报告' }}
          </button>
          <button
            type="button"
            class="ui-button"
            data-bulk-report-close
            aria-label="关闭批次报告"
            @click="emit('close')"
          >
            关闭 <span aria-hidden="true">×</span>
          </button>
        </div>
      </header>
      <section
        v-if="reportOpen"
        data-bulk-plan-report
        class="bulk-report-dialog-body"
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
          :compact-header="true"
        />
      </section>
    </dialog>
  </Teleport>
</template>
