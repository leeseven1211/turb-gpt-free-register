<script setup lang="ts">
import type { BulkIntentRecord } from './contracts';
import BulkReceiptRecovery from './BulkReceiptRecovery.vue';

defineProps<{
  summary: string;
  count: number | null;
  hasSource: boolean;
  hint: string;
  operationLabel: string;
  scopeLabel: string;
  maxConcurrency: number;
  error: string;
  existingBatchId: string;
  pendingReceipts: readonly BulkIntentRecord[] | null;
  disabled: boolean;
  recovering: boolean;
  creating: boolean;
  operationsCount: number;
}>();

const emit = defineEmits<{
  viewExistingBatch: [id: string];
  recover: [request?: BulkIntentRecord];
  createPaused: [];
}>();
</script>
<template>
  <aside class="bulk-card bulk-create-side">
    <div class="bulk-side-sticky">
      <div class="bulk-side-heading">
        <div>
          <span class="bulk-side-kicker">执行摘要</span>
          <strong data-bulk-create-summary>{{ summary }}</strong>
        </div>
      </div>
      <div
        class="bulk-side-big"
        :class="{ 'is-ready': count != null && count > 0, 'is-zero': count === 0 }"
        data-bulk-side-count
        role="status"
        aria-live="polite"
        aria-atomic="true"
      >
        {{ count == null ? (hasSource ? '创建时确认' : '匹配中') : `${count} 个` }}
      </div>
      <p class="bulk-side-hint" data-bulk-create-hint>{{ hint }}</p>
      <dl class="bulk-side-meta">
        <div>
          <dt>操作</dt>
          <dd data-bulk-side-operation>{{ operationLabel }}</dd>
        </div>
        <div>
          <dt>范围</dt>
          <dd data-bulk-side-scope>{{ scopeLabel }}</dd>
        </div>
        <div>
          <dt>本批并发</dt>
          <dd data-bulk-side-concurrency>{{ maxConcurrency }}</dd>
        </div>
      </dl>
      <p v-if="count != null && count >= 200" class="bulk-side-warning" data-bulk-side-warning>
        本批将处理 {{ count }} 个账号，建议核对并发与范围设置。
      </p>
      <p v-if="error" id="bulkCreateError" class="bulk-error" data-bulk-action-error role="alert">
        {{ error }}
      </p>
      <button
        v-if="existingBatchId"
        type="button"
        class="bulk-link"
        @click="emit('viewExistingBatch', existingBatchId)"
      >
        查看批次 #{{ existingBatchId }}
      </button>
      <BulkReceiptRecovery
        :pending="pendingReceipts"
        :disabled="disabled"
        :recovering="recovering"
        @recover="emit('recover', $event)"
      />
      <div class="bulk-side-actions">
        <button
          type="submit"
          class="ui-button ui-button--primary"
          data-bulk-submit
          :disabled="disabled || count === 0 || !operationsCount"
        >
          {{ creating ? '正在创建批次…' : '创建并执行' }}
        </button>
        <button
          type="button"
          class="ui-button"
          data-bulk-action="create-paused"
          :disabled="disabled || count === 0 || !operationsCount"
          @click="emit('createPaused')"
        >
          {{ creating ? '正在创建批次…' : '创建并暂停' }}
        </button>
      </div>
      <p class="bulk-side-foot">提交时固定账号范围，暂停后可随时恢复执行</p>
    </div>
  </aside>
</template>
