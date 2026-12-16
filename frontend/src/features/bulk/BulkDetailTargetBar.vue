<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import { label, number } from './bulkDetailPresentation';

const props = defineProps<{
  targetQuery: string;
  resultState: string;
  filters: string[];
  counts: Record<string, number>;
  totalCount: unknown;
  pageCount: number;
  selectedCount: number;
  writing: boolean;
  hasConfirm: boolean;
  retryOptions: readonly (readonly [string, string])[];
  retryCount: (choice: string) => number;
  retryChoice: string;
  filterChips: { key: string; label: string; title?: string; removeLabel: string }[];
}>();

const emit = defineEmits<{
  'update:retryChoice': [value: string];
  search: [query: string];
  filterState: [state: string];
  removeChip: [key: string];
  clearSelection: [];
  retry: [choice: string, event: Event];
}>();

const draftSearch = ref(props.targetQuery);
let searchTimer: ReturnType<typeof setTimeout> | undefined;

watch(
  () => props.targetQuery,
  (value) => {
    draftSearch.value = value;
  },
);

function commitSearch() {
  clearTimeout(searchTimer);
  searchTimer = undefined;
  emit('search', draftSearch.value.trim());
}

function onSearchInput() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(commitSearch, 300);
}

function clearSearch() {
  clearTimeout(searchTimer);
  searchTimer = undefined;
  draftSearch.value = '';
  if (props.targetQuery) emit('search', '');
}

const visibleStates = () =>
  props.filters.filter((state) => (props.counts[state] || 0) > 0 || props.resultState === state);

onBeforeUnmount(() => clearTimeout(searchTimer));
</script>
<template>
  <div class="bulk-results-heading">
    <div class="bulk-results-left">
      <h3>账号明细</h3>
      <div class="bulk-target-search" role="search">
        <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">
          <circle cx="7" cy="7" r="4.5" />
          <path d="m10.5 10.5 3 3" stroke-linecap="round" />
        </svg>
        <input
          v-model="draftSearch"
          type="search"
          data-bulk-target-search
          aria-label="搜索批次内账号"
          placeholder="搜索邮箱或账号 ID…"
          autocomplete="off"
          @input="onSearchInput"
          @keydown.enter.prevent="commitSearch"
          @keydown.esc.prevent="clearSearch"
        />
        <button
          v-if="draftSearch"
          type="button"
          class="bl-search-clear"
          aria-label="清空账号搜索"
          @click="clearSearch"
        >
          ×
        </button>
      </div>
    </div>
    <div class="bulk-retry-toolbar">
      <select
        :value="retryChoice"
        aria-label="重跑范围"
        @change="emit('update:retryChoice', ($event.target as HTMLSelectElement).value)"
      >
        <option v-for="[value, title] in retryOptions" :key="value" :value="value">{{ title }}</option>
      </select>
      <button
        type="button"
        class="ui-button ui-button--primary"
        data-bulk-action="retry"
        :disabled="writing || hasConfirm || !retryCount(retryChoice)"
        @click="emit('retry', retryChoice, $event)"
      >
        重跑{{ retryOptions.find((option) => option[0] === retryChoice)?.[1] }} ({{
          retryCount(retryChoice)
        }})
      </button>
      <button
        type="button"
        class="ui-button"
        data-bulk-action="retry-selected"
        :disabled="writing || hasConfirm || !selectedCount"
        @click="emit('retry', 'selected', $event)"
      >
        重跑勾选{{ selectedCount ? ' (' + selectedCount + ')' : '' }}
      </button>
    </div>
  </div>
  <div v-if="selectedCount > 0" class="bulk-selection-banner" role="status">
    <span>已选 {{ selectedCount }} 个账号（可跨页）</span>
    <div class="bulk-actions">
      <button
        type="button"
        class="bulk-link"
        :disabled="writing || hasConfirm"
        @click="emit('clearSelection')"
      >
        清空选择
      </button>
    </div>
  </div>
  <div v-if="visibleStates().length || resultState" class="bulk-state-strip" aria-label="快捷状态筛选">
    <button
      type="button"
      class="bulk-state-chip"
      :class="{ 'is-selected': !resultState }"
      data-bulk-state-chip=""
      @click="emit('filterState', '')"
    >
      全部 <strong>{{ number(totalCount) }}</strong>
    </button>
    <button
      v-for="state in visibleStates()"
      :key="state"
      type="button"
      class="bulk-state-chip"
      :class="{ 'is-selected': resultState === state }"
      :data-bulk-state-chip="state"
      @click="emit('filterState', resultState === state ? '' : state)"
    >
      {{ label(state) }} <strong>{{ counts[state] || 0 }}</strong>
    </button>
  </div>
  <div class="bulk-target-count-row" data-bulk-target-count-row>
    <span class="bulk-target-count" role="status">
      共 {{ number(totalCount) }} 个账号 · 当前页 {{ pageCount }} 个
    </span>
    <ListFilterSummary :items="filterChips" @remove="emit('removeChip', $event)" />
  </div>
</template>
