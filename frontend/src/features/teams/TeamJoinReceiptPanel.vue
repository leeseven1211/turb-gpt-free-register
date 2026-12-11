<script setup lang="ts">
import type { TeamJoinReceiptPage } from '../../api/teams/joinReceiptRead';
import type { JoinRequestDTO, JoinRequestItemDTO } from './contracts';
import type { BadgeTone } from './statusLabels';

defineProps<{
  receipt: JoinRequestDTO;
  receiptItems: TeamJoinReceiptPage | null;
  receiptLoading: boolean;
  receiptError: string;
  receiptPage: number;
  receiptTotalPages: number;
  receiptOutcomeBadge: (
    status: JoinRequestItemDTO['acceptance_status'],
  ) => { label: string; tone: BadgeTone };
  teamReasonLabel: (code?: string | null) => string;
}>();

const emit = defineEmits<{
  loadReceiptPage: [nextPage: number];
  openTask: [taskId: string, runId?: string | null];
}>();
</script>

<template>
  <div class="tm-preview-grid">
    <div class="tm-preview-stat">
      <span>待处理</span>
      <strong>{{ receipt.counts.pending_count }}</strong>
    </div>
    <div class="tm-preview-stat is-highlight">
      <span>已受理（含复用）</span>
      <strong>{{ receipt.counts.accepted_count }}</strong>
    </div>
    <div class="tm-preview-stat">
      <span>复用进行中</span>
      <strong>{{ receipt.counts.reused_count }}</strong>
    </div>
    <div class="tm-preview-stat">
      <span>跳过</span>
      <strong>{{ receipt.counts.skipped_count }}</strong>
    </div>
    <div class="tm-preview-stat">
      <span>受理失败</span>
      <strong>{{ receipt.counts.failed_count }}</strong>
    </div>
  </div>

  <button type="button" class="tm-btn tm-btn--sm" :disabled="receiptLoading" @click="emit('loadReceiptPage', receiptPage)">
    {{ receiptLoading ? '正在刷新回执…' : '刷新回执' }}
  </button>
  <div v-if="receiptError" class="tm-banner tm-banner--danger" role="alert">
    <div class="tm-banner__copy">{{ receiptError }}</div>
  </div>

  <div class="tm-candidate-list" style="max-height: 280px;" :aria-busy="receiptLoading">
    <div
      v-if="!receiptItems?.items.length"
      style="padding: 18px; text-align: center; color: var(--ui-color-text-secondary);"
    >
      当前页暂无明细条目。
    </div>
    <div
      v-for="item in receiptItems?.items ?? []"
      :key="item.ordinal"
      class="tm-candidate-row"
    >
      <div class="tm-cell-stack" style="min-width: 0; flex: 1;">
        <div class="tm-cell-primary">
          <span>目标账号</span>
          <span class="tm-mono" style="color: var(--ui-color-text-muted);">{{ item.account_id ? `#${item.account_id}` : `目标 ${item.ordinal + 1}` }}</span>
        </div>
        <div class="tm-cell-sub">
          {{ item.message || (item.reason_code ? teamReasonLabel(item.reason_code) : '等待后台处理') }}
        </div>
      </div>

      <div style="display: flex; align-items: center; gap: 8px; flex: none;">
        <span
          class="tm-badge"
          :class="`tm-badge--${receiptOutcomeBadge(item.acceptance_status).tone}`"
        >
          {{ receiptOutcomeBadge(item.acceptance_status).label }}
        </span>
        <button
          v-if="item.task_id"
          type="button"
          class="tm-btn tm-btn--soft tm-btn--sm"
          @click="emit('openTask', item.task_id, item.run_id)"
        >
          查看任务
        </button>
      </div>
    </div>
  </div>

  <div
    v-if="receiptTotalPages > 1"
    style="display: flex; align-items: center; justify-content: flex-end; gap: 8px;"
  >
    <button
      type="button"
      class="tm-btn tm-btn--sm"
      :disabled="receiptPage <= 1 || receiptLoading"
      @click="emit('loadReceiptPage', receiptPage - 1)"
    >
      上一页
    </button>
    <span class="tm-field__hint tm-tabular">
      第 {{ receiptPage }} / {{ receiptTotalPages }} 页（共 {{ receiptItems?.total ?? receipt.counts.unique_count }} 条）
    </span>
    <button
      type="button"
      class="tm-btn tm-btn--sm"
      :disabled="receiptPage >= receiptTotalPages || receiptLoading"
      @click="emit('loadReceiptPage', receiptPage + 1)"
    >
      下一页
    </button>
  </div>
</template>
