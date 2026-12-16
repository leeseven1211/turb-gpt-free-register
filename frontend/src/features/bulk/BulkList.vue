<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import CursorPagination from '../../components/CursorPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import BulkListFilters from './BulkListFilters.vue';
import BulkListKpis from './BulkListKpis.vue';
import BulkListTable from './BulkListTable.vue';
import type { BulkListDependencies, BulkNavigation } from './contracts';
import { useBulkList } from './useBulkList';
import {
  bulkListFilterChips,
  bulkListKpis,
  bulkListResultSegments,
  bulkListRows,
  operations,
  states,
} from './bulkListPresentation';

const props = defineProps<{ navigation: BulkNavigation; deps: BulkListDependencies }>();
const list = useBulkList(() => props.navigation, props.deps);
const {
  navigation: currentNavigation,
  items,
  summary,
  nextCursor,
  loading,
  visible,
  error,
  hasPrevious,
  stale,
} = list;
const filters = ref<InstanceType<typeof BulkListFilters>>();
const tableHost = ref<HTMLElement>();
const draftSearch = ref(currentNavigation.value.q || '');
let searchTimer: ReturnType<typeof setTimeout> | undefined;

watch(
  () => currentNavigation.value.q,
  (value) => {
    draftSearch.value = value || '';
  },
);

const rows = computed(() => bulkListRows(items.value, (value) => props.deps.callbacks.formatDateTime(value)));
const chips = computed(() => bulkListFilterChips(currentNavigation.value));
const kpis = computed(() => bulkListKpis(summary.value, chips.value.length > 0));
const resultSegments = computed(() => bulkListResultSegments(summary.value));

function selectKpiState(filterState: '' | 'active' | 'ended') {
  if (filterState === '') {
    if (currentNavigation.value.state) void list.applyFilters({ state: '' });
    return;
  }
  const nextState = currentNavigation.value.state === filterState ? '' : filterState;
  void list.applyFilters({ state: nextState });
}

function commitSearch() {
  clearTimeout(searchTimer);
  searchTimer = undefined;
  const trimmed = draftSearch.value.trim();
  if (trimmed !== (currentNavigation.value.q || '')) void list.applyFilters({ q: trimmed });
}

function onSearchInput() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(commitSearch, 300);
}

function clearSearch() {
  clearTimeout(searchTimer);
  searchTimer = undefined;
  draftSearch.value = '';
  if (currentNavigation.value.q) void list.applyFilters({ q: '' });
}

function open(id: string, resultState?: string) {
  if (!visible.value || stale.value) return;
  props.deps.callbacks.navigate('detail', {
    batch_id: id,
    ...(resultState ? { result_state: resultState } : {}),
  });
}

function report(id: string) {
  if (visible.value && !stale.value) props.deps.callbacks.navigate('detail', { batch_id: id }, true);
}

function canRender() {
  const selection = window.getSelection();
  return stale.value || !(selection?.toString() && tableHost.value?.contains(selection.anchorNode));
}

async function refresh(poll = false) {
  if (canRender()) await list.refresh(poll, canRender);
}

function setVisible(value: boolean) {
  if (!value) filters.value?.close();
  list.setVisible(value);
}

onBeforeUnmount(() => clearTimeout(searchTimer));
defineExpose({ refresh, setVisible });
</script>
<template>
  <section class="ui-list bl-root" aria-label="批次列表" :aria-busy="loading">
    <BulkListKpis
      :kpis="kpis"
      :result-segments="resultSegments"
      :active-state="currentNavigation.state || ''"
      @select-state="selectKpiState"
    />
    <div class="ui-list-toolbar bl-toolbar">
      <div class="ui-list-toolbar__main bl-toolbar-main">
        <span v-if="summary.total_batches != null" class="ui-list-count"
          >{{ Number(summary.total_batches).toLocaleString('zh-CN') }} 批</span
        >
        <div class="bl-search-wrap" role="search">
          <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
            <circle cx="7" cy="7" r="4.5" />
            <path d="m10.5 10.5 3 3" stroke-linecap="round" />
          </svg>
          <input
            v-model="draftSearch"
            type="search"
            data-bulk-list-search
            aria-label="搜索批次名称或编号"
            placeholder="搜索批次名称或编号…"
            autocomplete="off"
            @input="onSearchInput"
            @keydown.enter.prevent="commitSearch"
            @keydown.esc.prevent="clearSearch"
          />
          <button
            v-if="draftSearch"
            type="button"
            class="bl-search-clear"
            aria-label="清空批次搜索"
            @click="clearSearch"
          >
            ×
          </button>
        </div>
        <select
          class="bl-quick-select"
          aria-label="快捷筛选操作类型"
          data-bulk-quick-operation
          :value="currentNavigation.operation || ''"
          @change="list.applyFilters({ operation: ($event.target as HTMLSelectElement).value })"
        >
          <option value="">全部操作</option>
          <option v-for="(label, key) in operations" :key="key" :value="key">{{ label }}</option>
        </select>
        <select
          class="bl-quick-select"
          aria-label="快捷筛选运行状态"
          data-bulk-quick-state
          :value="currentNavigation.state || ''"
          @change="list.applyFilters({ state: ($event.target as HTMLSelectElement).value })"
        >
          <option value="">全部状态</option>
          <option v-for="(label, key) in states" :key="key" :value="key">{{ label }}</option>
        </select>
        <ListFilterSummary :items="chips" @remove="list.removeFilter" />
      </div>
      <div v-if="props.navigation.view === 'list'" class="ui-list-toolbar__actions">
        <button v-if="chips.length" type="button" class="ui-link" @click="list.resetFilters">清除筛选</button>
        <button
          type="button"
          class="ui-button ui-refresh-button"
          data-bulk-action="refresh"
          :disabled="loading"
          @click="list.refresh()"
        >
          {{ loading ? '刷新中…' : '刷新' }}
        </button>
        <button
          type="button"
          class="ui-button ui-button--primary"
          data-bulk-action="new"
          data-bulk-create
          @click="deps.callbacks.navigate('create')"
        >
          新建批次
        </button>
      </div>
    </div>
    <div v-if="error" class="ui-list-feedback is-error bl-error" role="alert">
      <span>{{ error }}</span><button
        type="button"
        class="ui-link"
        :disabled="loading"
        @click="list.refresh()"
      >
        重试</button
      ><button
        v-if="stale && currentNavigation.cursor"
        class="ui-link"
        type="button"
        :disabled="loading"
        @click="list.first"
      >
        返回首页</button
      ><button
        v-if="stale && hasPrevious"
        class="ui-link"
        type="button"
        :disabled="loading"
        @click="list.previous"
      >
        上一页
      </button>
    </div>
    <div
      ref="tableHost"
      class="ui-table-scroll bl-table-wrap"
      tabindex="0"
      role="region"
      aria-label="批次列表内容"
    >
      <BulkListTable
        :rows="rows"
        :stale="stale"
        :loading="loading"
        :error="error"
        :filtered="!!chips.length"
        @open="open"
        @report="report"
      >
        <BulkListFilters
          ref="filters"
          :navigation="currentNavigation"
          :view="props.navigation.view"
          @apply="list.applyFilters"
          @remove="list.removeFilter"
        />
      </BulkListTable>
    </div>
    <CursorPagination
      v-if="!stale"
      :has-previous="hasPrevious"
      :next-cursor="nextCursor"
      :item-count="items.length"
      :has-cursor="!!currentNavigation.cursor"
      :busy="loading"
      label="批次分页"
      @previous="list.previous"
      @next="list.next"
      @first="list.first"
    />
  </section>
</template>
