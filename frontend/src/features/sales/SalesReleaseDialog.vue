<script setup lang="ts">
defineProps<{
  count: number;
  busy: boolean;
  error: string;
}>();

const emit = defineEmits<{
  cancel: [];
  confirm: [];
}>();
</script>

<template>
  <section
    class="sales-dialog"
    role="alertdialog"
    aria-modal="true"
    aria-labelledby="salesReleaseTitle"
    aria-describedby="salesReleaseImpact"
    :aria-busy="busy"
  >
    <header>
      <div>
        <h2 id="salesReleaseTitle">移出贩卖区</h2>
        <p>将 {{ count }} 个销售条目移出贩卖区。</p>
      </div>
    </header>
    <div class="sales-dialog-body">
      <div id="salesReleaseImpact">
        源账号、销售历史和原归档状态会保留。有关联库存的条目请先撤回平台库存。同店有活动销售任务时，请等任务结束再操作。已有成交或订单的条目无法移出。
      </div>
      <div v-if="error" class="sales-notice sales-notice--warning" role="alert">
        {{ error }}
      </div>
    </div>
    <footer>
      <button type="button" class="ui-button" data-cancel-release :disabled="busy" @click="emit('cancel')">
        取消
      </button>
      <button
        type="button"
        class="ui-button ui-button--primary"
        data-confirm-release
        :disabled="busy"
        @click="emit('confirm')"
      >
        {{ busy ? '移出中…' : '确认移出' }}
      </button>
    </footer>
  </section>
</template>
