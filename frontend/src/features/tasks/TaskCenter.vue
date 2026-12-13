<script setup lang="ts">
import {nextTick, ref, watch} from 'vue';
import type {TaskAction, TaskFilters, TaskId} from '../../api/tasks';
import TaskDetail from './detail/TaskDetail.vue';
import TaskFiltersMenu from './TaskFilters.vue';
import {filterColumns} from './filterDefinitions';
import TaskTable from './TaskTable.vue';
import ListPagination from '../../components/ListPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import {notifyToast, type NotifyFn} from '../../shared/toast';
import {useTaskList} from './useTaskList';
import {useTaskActions} from './useTaskActions';
import '../../styles/task-center.css';

const props = defineProps<{notify?: NotifyFn}>();
const emit = defineEmits<{batch: [string, string?]; changed: []}>();
const list = useTaskList();
const {filters, page, size, pages, total, items, facets, selected, loading, error, visible,
  targetDraft, activeFilters, hasTeamFilter, filterChips} = list;
const detail = ref<InstanceType<typeof TaskDetail> | null>(null);
const table = ref<InstanceType<typeof TaskTable> | null>(null);
const {busy, skipped, selectedRows, counts, labels, action, bulk} = useTaskActions({
  list, refresh, changed: () => emit('changed'), notify: message => notifyToast(message, undefined, props.notify),
});
const openFilter = ref<string | null>(null);
const targetInput = ref<HTMLInputElement | null>(null);
watch(openFilter, key => {
  list.setFacetsVisible(key === 'mobile' || filterColumns.some(column => column.key === key && column.kind === 'select'));
});
function clearTargetSearch() {
  list.clearTargetSearch();
  targetInput.value?.focus();
}
function backToTeam() {
  if (!filters.team_id) return;
  (window as unknown as {TeamsPage?: {navigate?: (nav: unknown) => void}}).TeamsPage?.navigate?.({
    view: 'detail',
    team_id: filters.team_id,
    section: 'invitations',
  });
}
function openDetail(taskId: TaskId, runId?: TaskId | null, stepId?: string | null) { detail.value?.open(taskId, runId, stepId); }
async function open(options: {filters?: Partial<TaskFilters>; taskId?: TaskId; runId?: TaskId | null; stepId?: string | null} = {}) {
  if (options.filters) {
    if (!options.taskId) detail.value?.close?.();
    list.applyFilters(options.filters);
  }
  if (options.taskId) { await nextTick(); openDetail(options.taskId, options.runId, options.stepId); }
}
function setVisible(value: boolean) { if (!value) openFilter.value = null; list.setVisible(value); }
function closeDetail() { detail.value?.close(); }
async function refresh(options: {metadata?: boolean} = {}) {
  // 其他业务页只标记列表待刷新，返回任务中心时统一读取。
  if (visible.value) await list.refresh(options);
}
function changed() { void refresh(); emit('changed'); }
defineExpose({open, refresh, closeDetail, setVisible});
</script>
<template>
  <section v-show="visible" class="tc-root" data-list-outer aria-label="统一任务中心">
    <div class="ui-list tc-workspace">
      <ListToolbar :filtered="activeFilters.length > 0 || hasTeamFilter">
        <span class="ui-list-count tc-count" role="status">{{ total.toLocaleString() }} 个任务</span>
        <div class="tc-target-search" role="search">
          <input ref="targetInput" type="search" :value="targetDraft" placeholder="搜索目标邮箱 / 账号..." aria-label="搜索任务目标" autocomplete="off" @input="list.onTargetInput(($event.target as HTMLInputElement).value)" @keydown.enter.prevent="list.commitTarget(targetDraft)" @keydown.esc.prevent="clearTargetSearch">
          <button v-if="targetDraft" type="button" class="tc-target-search__clear" aria-label="清空目标搜索" title="清空目标搜索" @click="clearTargetSearch">×</button>
        </div>
        <span v-if="selectedRows.length" class="tc-selection" role="status">已选 {{ selectedRows.length }} 项</span>
        <div v-if="selectedRows.length" class="tc-bulk-actions" role="group" aria-label="选中任务批量操作"><button v-for="kind in (['retry', 'cancel', 'terminate', 'delete'] as TaskAction[])" :key="kind" type="button" class="ui-button" :class="{'ui-button--danger': kind === 'delete' || kind === 'terminate'}" :disabled="busy || !counts[kind]" @click="bulk(kind)">{{ labels[kind] }}{{ counts[kind] ? `（${counts[kind]}）` : '' }}</button></div>
        <ListFilterSummary :items="filterChips" @remove="list.removeFilter"/>
        <template #actions>
          <button v-if="filters.team_id" type="button" class="ui-button" @click="backToTeam">返回该 Team</button>
          <TaskFiltersMenu :model-value="filters" :facets="facets" :open="openFilter === 'mobile'" @update:model-value="list.updateFilters" @update:open="openFilter = $event ? 'mobile' : null"/>
          <button v-if="activeFilters.length || hasTeamFilter" type="button" class="ui-link" @click="list.applyFilters({})">清除筛选</button>
          <button type="button" class="ui-link tc-reset-columns" @click="table?.resetColumns()">恢复列宽</button>
          <button id="btnRefreshTasksV2" type="button" class="ui-button ui-refresh-button" :disabled="loading" @click="list.refresh()">{{ loading ? '刷新中…' : '刷新' }}</button>
        </template>
      </ListToolbar>
      <div v-if="(error && items.length) || skipped.length" class="ui-list-feedback tc-feedback" :class="{'is-error': error && items.length}" :role="error && items.length ? 'alert' : 'status'">
        <template v-if="error && items.length">
          <span>{{ error }}</span>
          <button type="button" class="ui-link" @click="list.refresh()">重试</button>
        </template>
        <div v-if="skipped.length" class="tc-skipped-feedback">
          <details>
            <summary>查看跳过原因</summary>
            <ul><li v-for="item in skipped" :key="item.id">#{{ item.id }}：{{ item.message }}</li></ul>
          </details>
          <button type="button" class="ui-link tc-feedback-dismiss" aria-label="关闭跳过原因" @click="skipped = []">关闭</button>
        </div>
      </div>
      <TaskTable ref="table" :filters="filters" :facets="facets" v-model:open-filter="openFilter" @update:filters="list.updateFilters" :items="items" :selected="selected" :loading="loading" :error="error" :busy="busy" @select="list.toggle" @select-page="list.togglePage" @detail="openDetail" @action="action" @batch="(id, round) => emit('batch', id, round)" @retry="list.refresh()"/>
      <ListPagination :page="page" :size="size" @update:page="list.setPage" @update:size="list.setSize" :pages="pages" :total="total" :busy="loading"/>
    </div>
  </section>
  <TaskDetail ref="detail" @refresh="changed"/>
</template>
<style>
.tc-row-actions {justify-content:center}
@media (max-width: 860px) {
  .tc-row-actions {justify-content:flex-start}
}
.tc-workspace .ui-list-toolbar {
  min-height: 48px;
  padding: 8px 14px;
  gap: 8px 12px;
}
.tc-workspace .ui-list-toolbar__main {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px 8px;
}
.tc-count {
  font-size: 12px;
  font-weight: 600;
  color: var(--ui-color-text-secondary);
  white-space: nowrap;
}
.tc-selection {
  flex: none;
  display: inline-flex;
  align-items: center;
  height: 24px;
  padding: 0 9px;
  border-radius: 999px;
  background: var(--ui-color-brand-soft, #eef2ff);
  color: var(--ui-color-brand, #4f46e5);
  font-size: 12px;
  font-weight: 600;
  white-space: nowrap;
}
.tc-bulk-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
  margin-left: 2px;
  padding-left: 10px;
  border-left: 1px solid var(--ui-color-border);
}
.tc-workspace .ui-list-toolbar :is(.ui-button, .ui-link, .tc-bulk-actions button) {
  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: 32px;
  min-height: 32px;
  padding: 0 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}
.tc-skipped-feedback {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
}
.tc-skipped-feedback details {
  flex: 1;
  min-width: 0;
}
.tc-feedback-dismiss {
  flex: none;
  font-size: 12px;
}
.tc-table td,
.tc-table .list-cell-primary,
.tc-table .list-cell-secondary,
.tc-table .tc-cell-line {
  overflow: hidden;
  text-overflow: ellipsis;
}
.tc-table thead th {
  position: sticky;
  top: 0;
  z-index: 6;
  background: #f8fafc;
}
.tc-table thead th:last-child {
  position: sticky;
  right: 0;
  z-index: 12;
  background: #f8fafc;
  border-left: 1px solid var(--ui-color-border);
  box-shadow: -6px 0 12px -6px rgba(15, 23, 42, .08);
  text-align: center;
}
.tc-table tbody td {
  background: #ffffff;
}
.tc-table tbody tr:hover td {
  background: #f8fafc;
}
.tc-table tbody tr.is-selected td {
  background: #eef2ff;
}
.tc-table tbody td:last-child {
  position: sticky;
  right: 0;
  z-index: 4;
  background: #ffffff;
  border-left: 1px solid var(--ui-color-border);
  box-shadow: -6px 0 12px -6px rgba(15, 23, 42, .08);
}
.tc-table tbody tr:hover td:last-child {
  background: #f8fafc;
}
.tc-table tbody tr.is-selected td:last-child {
  background: #eef2ff;
}
@media (max-width: 860px) {
  .tc-bulk-actions {
    flex-basis: 100%;
    margin-left: 0;
    padding-left: 0;
    border-left: 0;
  }
  .tc-table :is(th, td):last-child {
    position: static;
    border-left: 0;
    background: transparent;
    box-shadow: none;
  }
}
@media(max-width:680px) {
  .tc-workspace .ui-list-toolbar .tc-reset-columns {display:none}
  .tc-workspace .tc-target-search input {font-size:16px;min-height:40px}
}
</style>
