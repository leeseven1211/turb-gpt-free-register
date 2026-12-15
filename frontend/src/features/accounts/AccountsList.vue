<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, shallowReactive, watch } from 'vue';
import type { AccountsReadApi } from '../../api/accounts';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import type { AccountListView, AccountQueryAdapter } from './queryAdapter';
import ListPagination from '../../components/ListPagination.vue';
import AccountsListToolbar from './AccountsListToolbar.vue';
import AccountsTable from './AccountsTable.vue';
import { accountFilters, filterChips, type AccountFilterField } from './filterDefinitions';
import type { AccountPresentation, AccountsCallbacks } from './presentation';
import { useAccounts } from './useAccounts';
import { useAccountTooltip } from './useAccountTooltip';
import './accounts.css';
import './accounts-mobile.css';

const props = defineProps<{
  adapter: AccountQueryAdapter;
  api: AccountsReadApi;
  presentation: AccountPresentation;
  callbacks: AccountsCallbacks;
}>();

const list = useAccounts(props.adapter, props.api);
const {
  query,
  items,
  facets,
  searchTerms,
  total,
  page,
  size,
  pages,
  selected,
  loading,
  error,
  visible,
  invalidSearch,
  draftSearch,
  stale,
  pageSelected,
  pageIndeterminate,
} = list;

const table = ref<InstanceType<typeof AccountsTable>>(),
  toolbar = ref<InstanceType<typeof AccountsListToolbar>>();
const openFilter = ref<string | null>(null),
  documentVisible = useVisibilityGate(() => true);
const tooltip = useAccountTooltip({
  getRowSnapshot: list.getRowSnapshot,
  openPlanDetailsConsumer: list.openPlanDetailsConsumer,
});
// 列表统一管理行操作的在途状态，行按钮和菜单重建后仍读取同一份状态。
const pendingActions = shallowReactive(new Set<string>());
const rowActionKey = (action: string, id: string) => JSON.stringify([id, action]);
const isRowActionPending = (action: string, id: string) => pendingActions.has(rowActionKey(action, id));
const emailStatus = accountFilters.find((column) => column.key === 'email_status')!;
const chips = computed(() => [
  ...filterChips(query.value, props.presentation.facetLabel, facets.value),
  ...searchTerms.value.map((term, index) => ({
    key: `search:${index}`,
    label: `${term.label}：${term.display_value}`,
    title: `高级搜索 · 同时满足：${term.label}：${term.display_value}`,
    removeLabel: `移除${term.label}：${term.display_value}`,
  })),
]);

function changeFilter(key: AccountFilterField, value: string | readonly string[]) {
  if (key === 'plan') list.updateQuery({ plan: [...(value as readonly string[])] });
  else if (key === 'date_from' || key === 'date_to') list.updateQuery({ [key]: String(value) });
  else if (key === 'id' || key === 'email') list.updateFilters({ [key]: String(value) }, 250);
  else list.updateFilters({ [key]: [...(value as readonly string[])] });
}

function clearFilter(key: string) {
  if (key.startsWith('search:')) {
    const term = searchTerms.value[Number(key.slice(7))];
    if (term) list.removeSearchTerm({ ...term });
    toolbar.value?.focusSearch();
    return;
  }
  if (key === 'date') {
    list.updateQuery({ date_from: '', date_to: '' });
    return;
  }
  const column = accountFilters.find((item) => item.key === key);
  if (column) changeFilter(column.key as AccountFilterField, column.kind === 'text' ? '' : []);
}

function report(cause: unknown) {
  props.callbacks.notify?.(cause instanceof Error ? cause.message : '账号操作暂不可用');
}

async function invoke(action: string, id: string, trigger: HTMLElement | null) {
  if (stale.value || !visible.value || !documentVisible.value) return;
  const pendingKey = rowActionKey(action, id);
  if (pendingActions.has(pendingKey)) return;
  pendingActions.add(pendingKey);
  try {
    const context = list.getActionContext({
      ids: [id],
      requireEmails: action.startsWith('account-email-invalid:'),
    });
    await props.callbacks.invoke(action, context, trigger);
  } catch (cause) {
    report(cause);
  } finally {
    pendingActions.delete(pendingKey);
  }
}

function detail(id: string, trigger: HTMLElement | null) {
  if (stale.value || !visible.value || !documentVisible.value) return;
  const row = list.getRowSnapshot(id);
  if (!row) {
    report(new Error('账号详情暂不可用，请先刷新列表'));
    return;
  }
  let lease: ReturnType<typeof list.openPlanDetailsConsumer> | undefined;
  try {
    lease = list.openPlanDetailsConsumer(id);
    props.callbacks.openDetail(id, row, lease, trigger);
  } catch (cause) {
    lease?.release();
    report(cause);
  }
}

function setVisible(value: boolean) {
  if (!value) {
    openFilter.value = null;
    tooltip.close();
    props.callbacks.closeConsumers?.(false);
  }
  list.setVisible(value);
}

function setViewScope(view: AccountListView) {
  openFilter.value = null;
  list.setViewScope(view);
}

function clearSearch() {
  list.clearSearch();
  toolbar.value?.focusSearch();
}

function resetColumns() {
  table.value?.resetColumns();
}

async function refreshForImport(): Promise<boolean> {
  await list.refresh();
  return !error.value;
}

watch(
  [list.selected, list.selectedEmails, total, page, size, query, loading, visible],
  () =>
    props.callbacks.onStateChange?.(
      Object.freeze({
        selectedIds: Object.freeze([...selected.value]),
        selectedEmails: Object.freeze({ ...list.selectedEmails.value }),
        total: total.value,
        page: page.value,
        size: size.value,
        archived: query.value.archived,
        loading: loading.value,
        visible: visible.value,
      }),
    ),
  { immediate: true, flush: 'post' },
);

watch(
  [items, stale],
  () => {
    void nextTick(() => tooltip.sync());
  },
  { flush: 'post' },
);
watch(
  documentVisible,
  (isVisible) => {
    if (!isVisible) {
      openFilter.value = null;
      tooltip.close();
      props.callbacks.closeConsumers?.();
    }
  },
  { flush: 'sync' },
);
onBeforeUnmount(() => {
  tooltip.close();
  props.callbacks.closeConsumers?.();
});

defineExpose({
  refresh: list.refresh,
  refreshForImport,
  pollStatuses: list.pollStatuses,
  setVisible,
  setViewScope,
  openDetail: detail,
  setPage: list.setPage,
  updateQuery: list.updateQuery,
  updateFilters: list.updateFilters,
  getAccountSelectionSnapshot: list.getAccountSelectionSnapshot,
  getActionContext: list.getActionContext,
  getRowSnapshot: list.getRowSnapshot,
  openPlanDetailsConsumer: list.openPlanDetailsConsumer,
  removeAcknowledgedSelection: list.removeAcknowledgedSelection,
  clearSelection: list.clearSelection,
});
</script>
<template>
  <section v-show="visible" class="ac-root" aria-label="账号列表">
    <slot name="banner" />
    <AccountsListToolbar
      ref="toolbar"
      :chips="chips"
      :query="query"
      :facets="facets"
      :facet-label="presentation.facetLabel"
      :document-visible="documentVisible"
      :open-filter="openFilter"
      :loading="loading"
      :draft-search="draftSearch"
      :invalid-search="invalidSearch"
      :email-status="emailStatus"
      @update:open-filter="openFilter = $event"
      @change-filter="changeFilter"
      @clear-filter="clearFilter"
      @reset-filters="list.resetFilters"
      @reset-columns="resetColumns"
      @refresh="list.refresh"
      @submit-search="list.submitSearch"
      @clear-search="clearSearch"
      @search-draft="list.setSearchDraft"
      @composition-start="list.compositionStart"
      @composition-end="list.compositionEnd"
    >
      <template #actions>
        <slot name="actions" />
      </template>
    </AccountsListToolbar>
    <slot name="feedback" />
    <p v-if="invalidSearch" id="accountAdvancedSearchErrorV2" class="ac-feedback" role="alert">{{ error }}</p>
    <div v-else-if="error && items.length" class="ac-feedback" role="alert">
      <span>{{ error }}</span><button type="button" class="ac-link" @click="list.refresh">重试</button>
    </div>
    <AccountsTable
      ref="table"
      :items="items"
      :selected="selected"
      :query="query"
      :facets="facets"
      :presentation="presentation"
      :is-row-action-pending="isRowActionPending"
      :loading="loading"
      :error="error"
      :invalid-search="invalidSearch"
      :stale="stale"
      :visible="visible && documentVisible"
      :page-selected="pageSelected"
      :page-indeterminate="pageIndeterminate"
      :open-filter="openFilter"
      @update:open-filter="openFilter = $event"
      @filter="changeFilter"
      @clear-filter="clearFilter"
      @select="list.toggle"
      @select-page="list.togglePage"
      @action="invoke"
      @detail="detail"
      @retry="list.refresh"
    />
    <ListPagination
      compact
      :page="page"
      :size="size"
      :pages="pages"
      :total="total"
      :busy="loading"
      :page-sizes="[10, 20, 30, 50, 100]"
      label="账号列表分页"
      @update:page="list.setPage"
      @update:size="list.setSize"
    />
  </section>
</template>
