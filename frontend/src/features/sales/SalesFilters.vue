<script setup lang="ts">
import { computed } from 'vue';
import type { SalesListResponse, SalesShop, SalesSource } from '../../api/sales';
const props = defineProps<{
  total: number;
  status: string;
  counts: SalesListResponse['counts'];
  query: string;
  sourceId: string;
  shopId: number | null;
  sources: SalesSource[];
  shops: SalesShop[];
}>();
const emit = defineEmits<{
  status: [value: string];
  'update:query': [value: string];
  'update:sourceId': [value: string];
  'update:shopId': [value: number | null];
  search: [];
}>();
const statusTabs = [
  ['', '全部', 'all'],
  ['for_sale', '待售', 'for_sale'],
  ['listed', '已上架', 'listed'],
  ['sold', '已售出', 'sold'],
] as const;
const queryModel = computed({ get: () => props.query, set: (value: string) => emit('update:query', value) });
const sourceModel = computed({
  get: () => props.sourceId,
  set: (value: string) => emit('update:sourceId', value),
});
const shopModel = computed({
  get: () => props.shopId,
  set: (value: number | null) => emit('update:shopId', value),
});
</script>
<template>
  <div class="sales-tabs-bar">
    <div class="sales-tabs" role="tablist" aria-label="销售状态">
      <button
        v-for="[value, label, key] in statusTabs"
        :key="key"
        type="button"
        role="tab"
        :data-status="key"
        :aria-selected="status === value"
        :class="{ 'is-active': status === value }"
        @click="emit('status', value)"
      >
        {{ label }}<span>{{ counts[key as keyof typeof counts] }}</span>
      </button>
    </div>
    <slot name="head-actions" />
  </div>
  <div class="ui-list-toolbar sales-toolbar">
    <div class="ui-list-toolbar__main">
      <span class="ui-list-count">{{ total.toLocaleString() }} 条</span>
      <input
        v-model="queryModel"
        class="sales-search"
        type="search"
        placeholder="搜索邮箱、订单号或商品"
        aria-label="搜索销售条目"
        @keyup.enter="emit('search')"
      />
      <select v-model="sourceModel" aria-label="账号来源">
        <option value="">全部来源</option>
        <option v-for="source in sources" :key="source.id" :value="source.id">{{ source.name }}</option>
      </select>
      <select v-model="shopModel" aria-label="店铺">
        <option :value="null">全部店铺</option>
        <option v-for="shop in shops" :key="shop.id" :value="shop.id">{{ shop.name }}</option>
      </select>
      <slot name="bulk-actions" />
    </div>
    <slot name="actions" />
  </div>
</template>
