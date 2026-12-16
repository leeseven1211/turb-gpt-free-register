<script setup lang="ts">
import BulkScopeFilter from './BulkScopeFilter.vue';
import type { AccountQuerySpec } from '../accounts/queryAdapter';
import type { AccountFilterField } from '../accounts/filterDefinitions';

defineProps<{
  query: AccountQuerySpec;
  disabled: boolean;
  openFilter: string;
}>();

const emit = defineEmits<{
  'update:openFilter': [value: string];
  queryField: [field: AccountFilterField | 'q' | 'archived', value: string];
}>();

function value(event: Event) {
  return (event.target as HTMLInputElement).value;
}
</script>
<template>
  <div class="bulk-query-top">
    <label class="bulk-field bulk-query-search"
      ><span class="bulk-sr-only">邮箱或姓名</span
      ><input
        data-query="email"
        type="search"
        :value="query.filters.email"
        autocomplete="off"
        placeholder="搜索邮箱或姓名"
        :disabled="disabled"
        @input="emit('queryField', 'email', value($event))"
    /></label>
    <BulkScopeFilter
      field="date"
      label="创建日期"
      :current="openFilter"
      :disabled="disabled"
      :active="!!(query.date_from || query.date_to)"
      @update:current="emit('update:openFilter', $event)"
    >
      <label class="bulk-field"
        >创建日期从
        <input
          data-query="date_from"
          type="date"
          :value="query.date_from"
          :disabled="disabled"
          @input="emit('queryField', 'date_from', value($event))"
        />
      </label>
      <label class="bulk-field"
        >创建日期至（含当天）
        <input
          data-query="date_to"
          type="date"
          :value="query.date_to"
          :disabled="disabled"
          @input="emit('queryField', 'date_to', value($event))"
        />
      </label>
    </BulkScopeFilter>
    <BulkScopeFilter
      field="more"
      label="更多查询"
      :current="openFilter"
      :disabled="disabled"
      :active="!!query.q || query.archived !== '0'"
      @update:current="emit('update:openFilter', $event)"
    >
      <label class="bulk-field"
        >高级搜索
        <input
          data-query="q"
          type="search"
          :value="query.q"
          placeholder="如：协议 jp"
          autocomplete="off"
          :disabled="disabled"
          @input="emit('queryField', 'q', value($event))"
        />
      </label>
      <label class="bulk-field"
        >归档范围
        <select
          data-query="archived"
          :value="query.archived"
          :disabled="disabled"
          @change="emit('queryField', 'archived', value($event))"
        >
          <option value="0">未归档</option>
          <option value="only">仅归档</option>
          <option value="all">全部</option>
        </select>
      </label>
    </BulkScopeFilter>
  </div>
</template>
