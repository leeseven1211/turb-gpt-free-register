<script setup lang="ts">
import { computed, ref } from 'vue';
import CursorPagination from '../../components/CursorPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import BulkListFilters from './BulkListFilters.vue';
import BulkListTable from './BulkListTable.vue';
import type { BulkListDependencies, BulkNavigation } from './contracts';
import { useBulkList } from './useBulkList';
import {
  bulkListFilterChips,
  bulkListKpis,
  bulkListResultSegments,
  bulkListRows,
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
const rows = computed(() => bulkListRows(items.value, (value) => props.deps.callbacks.formatDateTime(value)));
const chips = computed(() => bulkListFilterChips(currentNavigation.value));
const kpis = computed(() => bulkListKpis(summary.value, chips.value.length > 0));
const resultSegments = computed(() => bulkListResultSegments(summary.value));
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
defineExpose({ refresh, setVisible });
</script>
<template>
  <section class="ui-list bl-root" aria-label="批次列表" :aria-busy="loading">
    <div
      v-if="kpis.length"
      class="bl-kpis"
      :style="{ '--bl-kpi-count': kpis.length }"
      aria-label="当前筛选范围的全部批次统计"
      title="统计覆盖当前筛选范围的全部批次；同一账号在不同批次分别计数，批次内取账号当前结果。"
    >
      <div
        v-for="kpi in kpis"
        :key="kpi.key"
        class="bl-kpi"
        :class="`is-${kpi.tone}`"
        :data-bulk-stat="kpi.key"
        :title="
          kpi.key === 'success_rate'
            ? '成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。'
            : undefined
        "
      >
        <span>{{ kpi.label }}</span>
        <div class="bl-kpi-value">
          <strong :title="kpi.display"
            >{{ kpi.display }}<small v-if="kpi.value !== null">{{ kpi.unit }}</small></strong
          >
          <span v-if="kpi.detail" class="bl-kpi-detail" :title="kpi.detail">{{ kpi.detail }}</span>
        </div>
        <span
          v-if="kpi.key === 'success_rate' && resultSegments.length"
          class="bl-kpi-rail"
          role="img"
          :aria-label="resultSegments.map((item) => `${item.label} ${item.value}`).join('，')"
          ><i
            v-for="segment in resultSegments"
            :key="segment.key"
            :class="`is-${segment.key}`"
            :style="{ width: segment.width }"
            aria-hidden="true"
          ></i
        ></span>
      </div>
    </div>
    <div class="ui-list-toolbar bl-toolbar">
      <div class="ui-list-toolbar__main bl-toolbar-main">
        <span v-if="summary.total_batches != null" class="ui-list-count"
          >{{ Number(summary.total_batches).toLocaleString('zh-CN') }} 批</span
        >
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
<style scoped src="./bulk-list.css"></style>
