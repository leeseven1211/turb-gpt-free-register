<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import ListPagination from '../../components/ListPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import { useColumnWidths } from '../../shared/useColumnWidths';
import EmailColumnFilter from './EmailColumnFilter.vue';
import ColumnResizer from '../../components/ColumnResizer.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import { keyOf, sourceLabels, statusLabels, usageLabels } from './presentation';
import EmailInventoryTable from './EmailInventoryTable.vue';
import type { useEmailInventory } from './useEmailInventory';
const props = defineProps<{
  owner: ReturnType<typeof useEmailInventory>;
  active: boolean;
  butlerLabel: string;
}>();
const emit = defineEmits<{ localImport: []; butlerImport: [] }>();
const state = props.owner.state;
const tableViewport = ref<HTMLElement>(),
  openAction = ref<string | null>(null);
watch(
  () => props.active,
  (value) => {
    if (!value) openAction.value = null;
  },
);
let resetScrollOnNextResult = false;
watch([() => state.page, () => state.pageSize, () => Object.values(state.filters)], () => {
  resetScrollOnNextResult = true;
});
watch(
  () => state.items,
  () => {
    if (!resetScrollOnNextResult || !tableViewport.value) return;
    tableViewport.value.scrollTop = 0;
    resetScrollOnNextResult = false;
  },
  { flush: 'post' },
);
const widths = useColumnWidths({
  defaults: [40, 228, 112, 104, 120, 160, 140, 164, 228],
  storageKey: 'gpt_console_table_widths_outlook',
  totalStorageKey: 'gpt_console_table_total_outlook',
  min: 28,
  max: 20000,
});
const checked = computed(() => state.items.filter((row) => state.selected.has(keyOf(row))).length);
const chips = computed(() =>
  Object.entries(state.filters)
    .filter(([key, value]) => value && (key !== 'source' || value !== 'all'))
    .map(([key, value]) => ({
      key,
      label: `${({ q: '邮箱', source: '类型', status: '状态', usedDate: '最近使用日期', usage: '使用情况' } as Record<string, string>)[key]}：${key === 'source' ? sourceLabels[value] || value : key === 'status' ? statusLabels[value] || value : key === 'usage' ? usageLabels[value] || value : value}`,
      removeLabel: key === 'usedDate' ? '移除used_date筛选' : `移除${key}筛选`,
    })),
);
const sources = computed(() =>
  Object.entries(sourceLabels)
    .filter(([key]) => key !== 'all')
    .map(([value, label]) => ({
      value,
      label,
      count: state.facets.source
        ? (state.facets.source.find((row) => row.value === value)?.count ?? 0)
        : undefined,
    })),
);
const statuses = computed(() =>
  [
    ...new Set([
      ...Object.keys(statusLabels),
      ...(state.facets.status || []).map((row) => row.value),
      state.filters.status,
    ]),
  ]
    .filter(Boolean)
    .map((value) => ({
      value,
      label: statusLabels[value] || value,
      count: state.facets.status
        ? (state.facets.status.find((row) => row.value === value)?.count ?? 0)
        : undefined,
    })),
);
const usageOptions = [
  { value: 'bound', label: usageLabels.bound },
  { value: 'replaced', label: usageLabels.replaced },
  { value: 'used_unbound', label: usageLabels.used_unbound },
  { value: 'account_deleted', label: usageLabels.account_deleted },
  { value: 'registered_unbound', label: usageLabels.registered_unbound },
];
function removeFilter(key: string) {
  props.owner.updateFilters({ [key]: key === 'source' ? 'all' : '' });
}
</script>
<template>
  <section class="ui-list em-list em-inventory" aria-label="邮箱池" :aria-busy="state.loading">
    <ListToolbar class="em-toolbar" :filtered="chips.length > 0">
      <span v-if="state.selected.size" class="ui-list-count">已选 {{ state.selected.size }} 个邮箱</span>
      <span v-if="state.pendingCommandId" class="ui-list-count" role="status"
        >正在执行批量命令（命令 {{ state.pendingCommandId }}）</span
      >
      <div v-if="state.selected.size" class="em-bulk-actions" role="group" aria-label="选中邮箱批量操作">
        <button class="ui-button" :disabled="state.busy" @click="owner.bulkStatus('available')">
          标记未使用</button
        ><button class="ui-button" :disabled="state.busy" @click="owner.bulkStatus('disabled')">
          停用选中</button
        ><button class="ui-button" :disabled="state.busy" @click="owner.bulkStatus('failed')">标失败</button
        ><button class="ui-button ui-button--danger" :disabled="state.busy" @click="owner.bulkDelete()">
          删除选中
        </button>
      </div>
      <ListFilterSummary :items="chips" @remove="removeFilter" />
      <template #actions>
        <button v-if="chips.length" class="ui-link" @click="owner.resetFilters()">清除筛选</button>
        <button class="ui-button" :disabled="state.busy || !state.items.length" @click="owner.copyPage()">
          复制当前页
        </button>
        <button class="ui-button" data-butler-opener @click="emit('butlerImport')">{{ butlerLabel }}</button>
        <button class="ui-button ui-button--primary" @click="emit('localImport')">导入邮箱</button>
        <button class="ui-link" @click="widths.resetColumns">恢复列宽</button>
        <button class="ui-button ui-refresh-button" :disabled="state.loading" @click="owner.refresh()">
          {{ state.loading ? '刷新中…' : '刷新' }}
        </button>
      </template>
    </ListToolbar>
    <div v-if="state.error" class="ui-list-feedback is-error" role="alert">
      {{ state.error }} <button class="ui-link" @click="owner.refresh()">重试</button>
    </div>
    <div
      ref="tableViewport"
      class="ui-table-scroll em-table-wrap"
      role="region"
      tabindex="0"
      aria-label="邮箱列表，可滚动"
      @scroll="openAction = null"
    >
      <EmailInventoryTable
        :items="state.items"
        :selected="state.selected"
        :column-widths="widths.widths.value"
        :table-width="widths.total.value"
        :busy="state.busy"
        :loading="state.loading"
        :error="state.error"
        v-model:open-action="openAction"
        @toggle="owner.toggle"
        @copy="owner.copyRow"
        @action="owner.rowAction"
      >
        <template #head>
          <thead>
            <tr>
              <th class="ui-col-check">
                <input
                  type="checkbox"
                  aria-label="全选当前页邮箱资源"
                  :checked="!!state.items.length && checked === state.items.length"
                  :indeterminate="checked > 0 && checked < state.items.length"
                  :disabled="!state.items.length"
                  @change="owner.togglePage(($event.target as HTMLInputElement).checked)"
                /><ColumnResizer
                  label="选择"
                  @start="widths.resize(0, $event)"
                  @nudge="widths.resizeWithKeyboard(0, $event)"
                />
              </th>
              <th>
                <EmailColumnFilter
                  label="邮箱"
                  :value="state.filters.q"
                  :active="active"
                  @change="owner.updateFilters({ q: $event })"
                /><ColumnResizer
                  label="邮箱"
                  @start="widths.resize(1, $event)"
                  @nudge="widths.resizeWithKeyboard(1, $event)"
                />
              </th>
              <th>
                <EmailColumnFilter
                  label="类型"
                  :value="state.filters.source"
                  empty-value="all"
                  :options="sources"
                  :active="active"
                  @change="owner.updateFilters({ source: $event })"
                /><ColumnResizer
                  label="类型"
                  @start="widths.resize(2, $event)"
                  @nudge="widths.resizeWithKeyboard(2, $event)"
                />
              </th>
              <th>
                <EmailColumnFilter
                  label="状态"
                  :value="state.filters.status"
                  :options="statuses"
                  :active="active"
                  @change="owner.updateFilters({ status: $event })"
                /><ColumnResizer
                  label="状态"
                  @start="widths.resize(3, $event)"
                  @nudge="widths.resizeWithKeyboard(3, $event)"
                />
              </th>
              <th>
                <EmailColumnFilter
                  label="使用情况"
                  :value="state.filters.usage"
                  :options="usageOptions"
                  :active="active"
                  @change="owner.updateFilters({ usage: $event })"
                /><ColumnResizer
                  label="使用情况"
                  @start="widths.resize(4, $event)"
                  @nudge="widths.resizeWithKeyboard(4, $event)"
                />
              </th>
              <th>
                凭证配置<ColumnResizer
                  label="凭证配置"
                  @start="widths.resize(5, $event)"
                  @nudge="widths.resizeWithKeyboard(5, $event)"
                />
              </th>
              <th>
                <EmailColumnFilter
                  label="最近活动"
                  type="date"
                  :value="state.filters.usedDate"
                  :active="active"
                  @change="owner.updateFilters({ usedDate: $event })"
                /><ColumnResizer
                  label="最近活动"
                  @start="widths.resize(6, $event)"
                  @nudge="widths.resizeWithKeyboard(6, $event)"
                />
              </th>
              <th>
                备注 / 原因<ColumnResizer
                  label="备注 / 原因"
                  @start="widths.resize(7, $event)"
                  @nudge="widths.resizeWithKeyboard(7, $event)"
                />
              </th>
              <th>
                操作<ColumnResizer
                  label="操作"
                  @start="widths.resize(8, $event)"
                  @nudge="widths.resizeWithKeyboard(8, $event)"
                />
              </th>
            </tr>
          </thead>
        </template>
      </EmailInventoryTable>
    </div>
    <ListPagination
      compact
      :page="state.page"
      :size="state.pageSize"
      :total="state.total"
      :busy="state.loading"
      :page-sizes="[10, 20, 30, 50, 100]"
      label="邮箱资源分页"
      @update:page="owner.setPage"
      @update:size="owner.setSize"
    />
  </section>
</template>
