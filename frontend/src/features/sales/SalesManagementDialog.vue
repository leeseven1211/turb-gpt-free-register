<script setup lang="ts">
import type { SalesApi, SalesShop, SalesSource } from '../../api/sales';
import SalesShopsTab from './SalesShopsTab.vue';
import SalesSourcesTab from './SalesSourcesTab.vue';

defineProps<{
  api: SalesApi;
  tab: 'shops' | 'sources';
  shops: SalesShop[];
  sources: SalesSource[];
  executorId: string;
  deleteBusy: boolean;
  notify: (message: string) => void;
}>();

const emit = defineEmits<{
  'update:tab': ['shops' | 'sources'];
  'update:deleteBusy': [boolean];
  metaChanged: [];
  shopDeleted: [number];
  close: [];
}>();
</script>

<template>
  <section
    class="sales-dialog sales-dialog--wide"
    role="dialog"
    aria-modal="true"
    aria-labelledby="salesManagementTitle"
  >
    <header>
      <div>
        <h2 id="salesManagementTitle">店铺与来源</h2>
        <p>这里只保存环境变量名称，不保存或展示真实 Token、授权码和交付资料。</p>
      </div>
      <button type="button" class="ui-button" @click="emit('close')">关闭</button>
    </header>
    <div class="sales-management-tabs">
      <button type="button" :class="{ 'is-active': tab === 'shops' }" @click="emit('update:tab', 'shops')">
        店铺
      </button>
      <button
        type="button"
        :class="{ 'is-active': tab === 'sources' }"
        @click="emit('update:tab', 'sources')"
      >
        账号来源
      </button>
    </div>
    <div class="sales-dialog-body sales-management">
      <SalesShopsTab
        v-if="tab === 'shops'"
        :api="api"
        :shops="shops"
        :executor-id="executorId"
        :delete-busy="deleteBusy"
        :notify="notify"
        @update:delete-busy="emit('update:deleteBusy', $event)"
        @meta-changed="emit('metaChanged')"
        @shop-deleted="emit('shopDeleted', $event)"
      />
      <SalesSourcesTab
        v-else
        :api="api"
        :sources="sources"
        :notify="notify"
        @meta-changed="emit('metaChanged')"
      />
    </div>
  </section>
</template>
