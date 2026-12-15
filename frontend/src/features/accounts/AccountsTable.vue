<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch, type DeepReadonly } from 'vue';
import type { AccountFacets } from '../../api/accounts';
import type { AccountQuerySpec } from './queryAdapter';
import type { AccountViewRow } from './useAccounts';
import MobileListTools from '../../components/MobileListTools.vue';
import ColumnResizer from '../../components/ColumnResizer.vue';
import TableState from '../../components/TableState.vue';
import { useAccountColumnWidths } from './useAccountColumnWidths';
import AccountFilters from './AccountFilters.vue';
import AccountsTableRow from './AccountsTableRow.vue';
import { accountFilters, type AccountFilterField } from './filterDefinitions';
import {
  accountColumns,
  actionFromTarget,
  type AccountCellModel,
  type AccountHtmlCellKey,
  type AccountPresentation,
  type AccountRenderRow,
} from './presentation';

const props = defineProps<{
  items: readonly DeepReadonly<AccountViewRow>[];
  selected: ReadonlySet<string>;
  query: DeepReadonly<AccountQuerySpec>;
  facets: DeepReadonly<AccountFacets>;
  presentation: AccountPresentation;
  isRowActionPending?: (action: string, id: string) => boolean;
  loading: boolean;
  error: string;
  invalidSearch: boolean;
  stale: boolean;
  visible: boolean;
  pageSelected: boolean;
  pageIndeterminate: boolean;
  openFilter: string | null;
}>();
const emit = defineEmits<{
  select: [string, boolean];
  selectPage: [boolean];
  action: [string, string, HTMLElement];
  detail: [string, HTMLElement | null];
  retry: [];
  filter: [AccountFilterField, string | readonly string[]];
  clearFilter: [string];
  'update:openFilter': [string | null];
}>();

const { widths, total, resize, resizeWithKeyboard, resetColumns } = useAccountColumnWidths();
const root = ref<HTMLElement>(),
  openAction = ref<string | null>(null);
const bodyColumns = accountColumns.filter((column) => column.cell);
const htmlCellKeys = bodyColumns.flatMap(({ cell }) => (cell && cell !== 'password' ? [cell] : []));

const rows = computed(() =>
  (props.stale && props.loading ? [] : props.items).map((row) => ({
    row,
    id: String(row.id),
    cells: Object.fromEntries(htmlCellKeys.map((key) => [key, props.presentation.cell(key, row)])) as Record<
      AccountHtmlCellKey,
      AccountCellModel
    >,
    menu: props.presentation.menu(row),
    invalidBadge: props.presentation.emailInvalidBadge(row),
    mobile: props.presentation.mobileSummary(row),
    tone: props.presentation.rowTone(row),
  })),
);

const filterFor = (key: string) => accountFilters.find((column) => column.key === key)!;

function handleRowClick(event: MouseEvent, row: AccountRenderRow) {
  if (props.stale || !props.visible) {
    event.preventDefault();
    event.stopPropagation();
    return;
  }
  const target = event.target instanceof Element ? event.target : null;
  const detail = target?.closest<HTMLElement>('[data-account-detail-id]');
  if (detail) {
    event.preventDefault();
    event.stopPropagation();
    emit('detail', String(row.id), detail);
    return;
  }
  const found = actionFromTarget(event.target);
  if (found) {
    event.preventDefault();
    event.stopPropagation();
    openAction.value = null;
    emit('action', found.action, String(row.id), found.trigger);
    return;
  }
  if (
    window.matchMedia('(max-width:860px)').matches &&
    !target?.closest('button,a,input,label,[role="dialog"]')
  )
    emit('detail', String(row.id), null);
}

function closeMenu() {
  openAction.value = null;
}

function onPageScroll(event: Event) {
  if (event.target instanceof Element && event.target.closest('.ac-row-menu')) return;
  closeMenu();
}

watch(
  () => props.visible,
  (value) => {
    if (!value) closeMenu();
  },
);
watch(
  () => props.stale,
  (value) => {
    if (value) closeMenu();
  },
);
watch(
  () => props.items,
  (items) => {
    if (openAction.value && !items.some((row) => String(row.id) === openAction.value)) closeMenu();
  },
);
onMounted(() => {
  window.addEventListener('resize', closeMenu);
  window.addEventListener('scroll', onPageScroll, true);
});
onBeforeUnmount(() => {
  window.removeEventListener('resize', closeMenu);
  window.removeEventListener('scroll', onPageScroll, true);
});
defineExpose({ resetColumns });
</script>
<template>
  <MobileListTools
    label="全选当前页账号"
    :checked="pageSelected"
    :indeterminate="pageIndeterminate"
    :disabled="stale || !items.length"
    @change="emit('selectPage', $event)"
  />
  <div
    data-list-scroll
    ref="root"
    class="accounts-table-v2-wrap ac-table-scroll"
    tabindex="0"
    aria-label="账号列表，可横向滚动"
    :aria-busy="loading"
    @scroll="closeMenu"
  >
    <table
      class="accounts-table-v2 ac-table"
      :style="{ width: `${total}px` }"
      :data-stale="stale || undefined"
    >
      <caption class="ac-sr-only">
        账号资产，支持跨页选择
      </caption>
      <colgroup>
        <col v-for="(width, index) in widths" :key="index" :style="{ width: `${width}px` }" />
      </colgroup>
      <thead>
        <tr>
          <th
            v-for="(column, index) in accountColumns"
            :key="column.key"
            scope="col"
            :class="column.className"
          >
            <input
              v-if="column.key === 'selection'"
              id="accountsSelectAllV2"
              type="checkbox"
              aria-label="全选当前页账号"
              :checked="pageSelected"
              :indeterminate="pageIndeterminate"
              :disabled="stale || !items.length"
              @change="emit('selectPage', ($event.target as HTMLInputElement).checked)"
            />
            <AccountFilters
              v-else-if="column.filter"
              :column="filterFor(column.filter)"
              :query="query"
              :facets="facets"
              :label="presentation.facetLabel"
              :open="visible && openFilter === column.filter"
              @update:open="emit('update:openFilter', $event ? column.filter : null)"
              @change="(key, value) => emit('filter', key, value)"
              @clear="emit('clearFilter', $event)"
            />
            <template v-else>{{ column.label }}</template>
            <ColumnResizer
              v-if="index"
              :label="column.label"
              @start="resize(index, $event)"
              @nudge="resizeWithKeyboard(index, $event)"
            />
          </th>
        </tr>
      </thead>
      <tbody id="accountsBodyV2">
        <AccountsTableRow
          v-for="entry in rows"
          :key="entry.id"
          :entry="entry"
          :selected="selected.has(entry.id)"
          :stale="stale"
          :visible="visible"
          :menu-open="visible && !stale && openAction === entry.id"
          :body-columns="bodyColumns"
          :presentation="presentation"
          :is-row-action-pending="isRowActionPending"
          @update:menu-open="openAction = $event ? entry.id : null"
          @select="(id, checked) => emit('select', id, checked)"
          @row-click="handleRowClick"
        />
        <TableState
          v-if="!rows.length"
          class="ac-empty"
          :colspan="accountColumns.length"
          :loading="loading"
          :error="invalidSearch ? '' : error"
          loading-title="正在加载账号"
          loading-text="正在同步账号状态和授权信息"
          error-title="账号加载失败"
          :title="invalidSearch ? '搜索条件有误' : '暂无匹配账号'"
          :text="
            invalidSearch
              ? '请按输入框旁的提示修改，或清空高级搜索。'
              : '可移除部分搜索条件，或切换活跃与归档账号视图。'
          "
          retry-label="重试"
          @retry="emit('retry')"
        />
      </tbody>
    </table>
  </div>
</template>
