<script setup lang="ts">
import type { SalesReceipt, SalesShop } from '../../api/sales';
import { syncError, syncTime } from './salesPresentation';

defineProps<{
  metaError: string;
  metaLoading: boolean;
  batchReceipts: SalesReceipt[];
  syncErrors: SalesShop[];
}>();

const emit = defineEmits<{
  retryMeta: [];
  dismissReceipts: [];
}>();
</script>

<template>
  <div v-if="metaError" class="ui-list-feedback is-error sales-meta-error" data-sales-meta-error role="alert">
    <span>{{ metaError }}</span>
    <button type="button" class="ui-link" :disabled="metaLoading" @click="emit('retryMeta')">重试</button>
  </div>
  <div
    v-if="batchReceipts.length"
    class="ui-list-feedback is-error sales-receipt-banner"
    data-sales-batch-receipts
    role="alert"
  >
    <div class="sales-receipt-head">
      <span>以下条目处理失败，已保留勾选以便重试。</span>
      <button type="button" class="ui-link" data-dismiss-receipts @click="emit('dismissReceipts')">
        关闭
      </button>
    </div>
    <ul class="sales-receipt-list">
      <li v-for="receipt in batchReceipts" :key="receipt.id">
        #{{ receipt.id }} · {{ receipt.status }}
        <template v-if="receipt.error_code"> · {{ receipt.error_code }}</template>
        <template v-if="receipt.message">：{{ receipt.message }}</template>
      </li>
    </ul>
  </div>
  <div
    v-for="shop in syncErrors"
    :key="shop.id"
    class="sales-sync-error"
    :data-shop-sync-error="shop.id"
    role="alert"
  >
    <strong>{{ shop.name }}：{{ syncError(shop) }}</strong>
    <span>上次成功同步：{{ syncTime(shop.last_synced_at) }}；列表保留上次确认的数据。</span>
  </div>
</template>
