<script setup lang="ts">
import { ref, type DeepReadonly } from 'vue';
import type { AccountFacets } from '../../api/accounts';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import AccountFilters from './AccountFilters.vue';
import type { AccountColumn, AccountFacetLabel, AccountFilterField } from './filterDefinitions';
import type { AccountQuerySpec } from './queryAdapter';

defineProps<{
  chips: { key: string; label: string; title: string; removeLabel: string }[];
  query: DeepReadonly<AccountQuerySpec>;
  facets: DeepReadonly<AccountFacets>;
  facetLabel: AccountFacetLabel;
  documentVisible: boolean;
  openFilter: string | null;
  loading: boolean;
  draftSearch: string;
  invalidSearch: boolean;
  emailStatus: AccountColumn;
}>();

const emit = defineEmits<{
  'update:openFilter': [string | null];
  changeFilter: [AccountFilterField, string | readonly string[]];
  clearFilter: [string];
  resetFilters: [];
  resetColumns: [];
  refresh: [];
  submitSearch: [];
  clearSearch: [];
  searchDraft: [string];
  compositionStart: [];
  compositionEnd: [string];
}>();

const search = ref<HTMLInputElement>();

defineExpose({
  focusSearch: () => search.value?.focus(),
});
</script>
<template>
  <div class="ac-toolbar">
    <div v-if="chips.length" class="ac-toolbar-main">
      <ListFilterSummary :items="chips" @remove="emit('clearFilter', $event)" />
    </div>
    <slot name="actions" />
    <div class="ac-toolbar-utilities">
      <div class="ac-mobile-filters">
        <AccountFilters
          :query="query"
          :facets="facets"
          :label="facetLabel"
          :open="documentVisible && openFilter === 'all'"
          @update:open="emit('update:openFilter', $event ? 'all' : null)"
          @change="(key, value) => emit('changeFilter', key, value)"
          @clear="emit('clearFilter', $event)"
        />
      </div>
      <button
        v-show="chips.length"
        id="btnResetAccountFiltersV2"
        type="button"
        class="ac-link"
        title="清除全部列筛选"
        @click="emit('resetFilters')"
      >
        清除筛选</button
      ><button
        id="btnResetAccountsColumnsV2"
        type="button"
        class="ac-link"
        title="恢复账号列表默认列宽"
        @click="emit('resetColumns')"
      >
        恢复列宽</button
      ><button
        id="btnRefreshAccountsV2"
        type="button"
        class="ac-button ui-refresh-button"
        :disabled="loading"
        @click="emit('refresh')"
      >
        {{ loading ? '刷新中…' : '刷新' }}
      </button>
      <div class="ac-toolbar-filters">
        <form class="ac-search" role="search" @submit.prevent="emit('submitSearch')">
          <label for="accountAdvancedSearchV2">高级搜索</label
          ><input
            id="accountAdvancedSearchV2"
            ref="search"
            type="search"
            :value="draftSearch"
            placeholder="空格或 / 组合，如：协议 jp"
            autocomplete="off"
            aria-describedby="accountAdvancedSearchHintV2 accountAdvancedSearchErrorV2"
            :aria-invalid="invalidSearch || undefined"
            @keydown.esc.prevent="emit('clearSearch')"
            @input="emit('searchDraft', ($event.target as HTMLInputElement).value)"
            @compositionstart="emit('compositionStart')"
            @compositionend="emit('compositionEnd', ($event.target as HTMLInputElement).value)"
          /><button
            v-if="draftSearch"
            type="button"
            aria-label="清空高级搜索"
            title="清空高级搜索"
            @click="emit('clearSearch')"
          >
            ×
          </button>
        </form>
        <span id="accountAdvancedSearchHintV2" class="ac-sr-only"
          >空格或 / 表示同时满足；支持方式、地区、邮箱、姓名、来源、备注、ID。完整文字加双引号。</span
        >
        <AccountFilters
          :column="emailStatus"
          :query="query"
          :facets="facets"
          :label="facetLabel"
          :open="documentVisible && openFilter === 'email_status'"
          @update:open="emit('update:openFilter', $event ? 'email_status' : null)"
          @change="(key, value) => emit('changeFilter', key, value)"
          @clear="emit('clearFilter', $event)"
        />
      </div>
    </div>
  </div>
</template>
