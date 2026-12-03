<script setup lang="ts">
import {computed, nextTick, onBeforeUnmount, ref, watch} from 'vue';
import {tasksApi, type OperationTask, type TaskAction, type TaskFilters, type TaskId} from '../../api/tasks';
import {BulkMutationPendingError} from '../../api/bulkMutations';
import TaskDetail from './detail/TaskDetail.vue';
import TaskFiltersMenu from './TaskFilters.vue';
import FilterPopover from '../../components/FilterPopover.vue';
import {clearColumnFilter, filterColumns, filterSummary, isFilterActive, selectedTaskTypes} from './filterDefinitions';
import TaskTable from './TaskTable.vue';
import ListPagination from '../../components/ListPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import {diagnosticReasonLabels} from './diagnostic';
import {eligible, isActive, label, labels as taskLabels, record} from './presentation';
import {notifyToast, type NotifyFn} from '../../shared/toast';
import {useTaskList} from './useTaskList';
import '../../styles/task-center.css';

const props = defineProps<{notify?: NotifyFn}>();
const emit = defineEmits<{batch: [string, string?]; changed: []}>();
const list = useTaskList();
const {filters, page, size, pages, total, items, facets, diagnosticCoverage, selected, loading, error, visible} = list;
const detail = ref<InstanceType<typeof TaskDetail> | null>(null);
const table = ref<InstanceType<typeof TaskTable> | null>(null);
const busy = ref(false);
const openFilter = ref<string | null>(null);
const targetInput = ref<HTMLInputElement | null>(null);
const targetDraft = ref(filters.target || '');
let targetTimer: ReturnType<typeof setTimeout> | undefined;
watch(() => filters.target, value => {
  clearTimeout(targetTimer);
  targetDraft.value = value || '';
});
onBeforeUnmount(() => clearTimeout(targetTimer));
watch(openFilter, key => {
  list.setFacetsVisible(key === 'mobile' || key === 'diagnostics' || filterColumns.some(column => column.key === key && column.kind === 'select'));
});
const diagnosticKeys = ['failure_step', 'reason_category', 'reason_code', 'diagnostic_state'] as const;
const diagnosticColumns = computed(() => filterColumns.filter(column => diagnosticKeys.includes(column.key as typeof diagnosticKeys[number])));
const diagnosticCount = computed(() => diagnosticColumns.value.filter(column => isFilterActive(column, filters)).length);
const diagnosticAllLabels: Record<string, string> = {failure_step: '全部失败步骤', reason_category: '全部原因类别', reason_code: '全部具体原因', diagnostic_state: '全部诊断状态'};
function diagnosticOptions(group: string, field: keyof TaskFilters) {
  const source = facets.value[group] || [];
  const facetMap = new Map(source.map(item => [item.value, item]));
  const known = group === 'reason_code' ? diagnosticReasonLabels : (taskLabels[group] || {});
  const selectedValue = filters[field];
  const values = new Set([...Object.keys(known), ...source.map(item => item.value), ...(selectedValue ? [selectedValue] : [])]);
  return [...values].filter(Boolean).map(value => ({
    value,
    text: facetMap.get(value)?.label || (group === 'reason_code' ? (diagnosticReasonLabels[value] || value) : label(group, value)),
    count: facetMap.get(value)?.count,
  }));
}
function clearDiagnostics() {
  updateFilters({...filters, failure_step: '', reason_category: '', reason_code: '', diagnostic_state: ''});
  openFilter.value = null;
}
const activeFilters = computed(() => filterColumns.filter(column => isFilterActive(column, filters)));
const hasTeamFilter = computed(() => Boolean(filters.team_id));
const filterChips = computed(() => {
  const chips = activeFilters.value.map(column => {
    const title = `${column.label}：${filterSummary(column, filters, facets.value)}`;
    const count = column.key === 'type' ? selectedTaskTypes(filters.type).length : 0;
    return {key: column.key as string, label: count > 2 ? `类型：已选 ${count} 种` : title,
      title, removeLabel: `清除${column.label}筛选`};
  });
  if (filters.team_id) {
    const label = `Team：#${filters.team_id}`;
    chips.push({key: 'team_id', label, title: label, removeLabel: '清除 Team 筛选'});
  }
  return chips;
});
const skipped = ref<{id: TaskId; message: string}[]>([]);
const selectedRows = computed(() => items.value.filter(task => selected.value.has(task.id)));
const counts = computed(() => Object.fromEntries((['retry', 'cancel', 'terminate', 'delete'] as TaskAction[])
  .map(action => [action, selectedRows.value.filter(task => eligible(task, action)).length])));
const labels: Record<TaskAction, string> = {retry: '重跑', cancel: '取消排队', terminate: '终止运行', delete: '删除'};
function updateFilters(value: TaskFilters) { Object.assign(filters, value); }
function commitTarget(rawValue: string) {
  clearTimeout(targetTimer);
  const next = rawValue.trim();
  if (next === (filters.target || '')) return;
  updateFilters({...filters, target: next});
}
function onTargetInput(value: string) {
  targetDraft.value = value;
  clearTimeout(targetTimer);
  targetTimer = setTimeout(() => commitTarget(value), 250);
}
function clearTargetSearch() {
  clearTimeout(targetTimer);
  targetDraft.value = '';
  commitTarget('');
  targetInput.value?.focus();
}
function removeFilter(key: string) {
  if (key === 'team_id') {
    updateFilters({...filters, team_id: ''});
    return;
  }
  const column = filterColumns.find(column => column.key === key);
  if (column) updateFilters(clearColumnFilter(column, filters));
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
async function action(task: OperationTask, action: TaskAction) {
  if (busy.value) return;
  if (action === 'delete' && isActive(task)) return;
  if (action !== 'retry') {
    const text = action === 'delete' ? `确定删除任务 #${task.id}？\n\n任务会从任务中心隐藏，历史审计记录仍会保留。`
      : task.status === 'queued' ? `确定取消排队中的任务 #${task.id}？`
        : `确定终止任务 #${task.id}？\n\n任务会立即收口，已发出的远端请求证据会保留。`;
    if (!window.confirm(text)) return;
  }
  busy.value = true; skipped.value = [];
  try {
    const result = await tasksApi.action(task.id, action);
    const response = record(result.data || result);
    const msg = action === 'retry' ? response.round_id || response.bulk_round_id ? '重跑已受理，已创建所属批次的新轮次' : '任务已重新入队'
      : action === 'delete' ? '任务已删除' : result.state === 'cancelled' ? '任务已取消' : '任务已终止，原请求证据已保留';
    notifyToast(msg, undefined, props.notify);
    selected.value.delete(task.id);
    await refresh();
    emit('changed');
  } catch (cause) { notifyToast(`${labels[action]}失败：${cause instanceof Error ? cause.message : String(cause)}`, undefined, props.notify); }
  finally { busy.value = false; }
}
async function bulk(action: TaskAction) {
  if (busy.value) return;
  const targets = selectedRows.value.filter(task => eligible(task, action));
  if (!targets.length) return;
  const help = action === 'retry' ? '原任务记录和运行日志会保留，废号或无重跑来源的任务会跳过。'
    : action === 'cancel' ? '只取消尚未开始的排队任务。' : action === 'delete'
      ? '任务会从任务中心隐藏，历史审计记录仍会保留。' : '运行中的任务会立即收口，已发出的远端请求证据会保留。';
  if (!window.confirm(`确定${labels[action]}选中的 ${targets.length} 个任务吗？\n\n${help}`)) return;
  busy.value = true; skipped.value = [];
  try {
    const ids = targets.map(task => task.id);
    const result = action === 'terminate'
      ? await tasksApi.bulk(action, ids, {onAccepted: receipt => {
        notifyToast(`终止请求已受理，正在等待结果（命令 ${receipt.command_id}）`, undefined, props.notify);
      }})
      : await tasksApi.bulk(action, ids);
    const accepted = Array.isArray(result.accepted) ? result.accepted : [];
    skipped.value = (result.skipped || []).map(item => ({id: item.task_id, message: item.error || item.message || '操作未接受'}));
    const acceptedCount = Number(result.accepted_count ?? accepted.length);
    let msg = '';
    if (action === 'cancel') {
      const cancelled = accepted.filter(item => item.state === 'cancelled').length;
      const cancelling = accepted.filter(item => item.state === 'cancelling').length;
      msg = `已取消 ${cancelled} 个，取消中 ${cancelling} 个${acceptedCount - cancelled - cancelling > 0 ? `，已受理 ${acceptedCount - cancelled - cancelling} 个` : ''}`;
    } else { msg = `已${labels[action]} ${acceptedCount} 个`; }
    const acceptedIds = new Set(accepted.map(item => String(item.task_id)));
    selected.value = new Set([...selected.value].filter(id => !acceptedIds.has(String(id))));
    if (skipped.value.length) msg += `，跳过 ${skipped.value.length} 个`;
    notifyToast(msg, undefined, props.notify);
    await refresh(); emit('changed');
  } catch (cause) { notifyToast(cause instanceof BulkMutationPendingError
    ? cause.message : `${labels[action]}失败：${cause instanceof Error ? cause.message : String(cause)}`, undefined, props.notify); }
  finally { busy.value = false; }
}
defineExpose({open, refresh, closeDetail, setVisible});
</script>
<template>
  <section v-show="visible" class="tc-root" aria-label="统一任务中心">
    <div class="ui-list tc-workspace">
      <ListToolbar :filtered="activeFilters.length > 0 || hasTeamFilter">
        <span class="ui-list-count tc-count" role="status">{{ total.toLocaleString() }} 个任务</span>
        <div class="tc-target-search" role="search">
          <input ref="targetInput" type="search" :value="targetDraft" placeholder="搜索目标邮箱 / 账号..." aria-label="搜索任务目标" autocomplete="off" @input="onTargetInput(($event.target as HTMLInputElement).value)" @keydown.enter.prevent="commitTarget(targetDraft)" @keydown.esc.prevent="clearTargetSearch">
          <button v-if="targetDraft" type="button" class="tc-target-search__clear" aria-label="清空目标搜索" title="清空目标搜索" @click="clearTargetSearch">×</button>
        </div>
        <span v-if="selectedRows.length" class="tc-selection" role="status">已选 {{ selectedRows.length }} 项</span>
        <div v-if="selectedRows.length" class="tc-bulk-actions" role="group" aria-label="选中任务批量操作"><button v-for="kind in (['retry', 'cancel', 'terminate', 'delete'] as TaskAction[])" :key="kind" type="button" class="ui-button" :class="{'ui-button--danger': kind === 'delete' || kind === 'terminate'}" :disabled="busy || !counts[kind]" @click="bulk(kind)">{{ labels[kind] }}{{ counts[kind] ? `（${counts[kind]}）` : '' }}</button></div>
        <ListFilterSummary :items="filterChips" @remove="removeFilter"/>
        <template #actions>
          <button v-if="filters.team_id" type="button" class="ui-button" @click="backToTeam">返回该 Team</button>
          <div class="tc-diag-trigger">
            <FilterPopover label="原因筛选" :trigger-label="diagnosticCount ? `原因筛选（${diagnosticCount}）` : '原因筛选'" :active="diagnosticCount > 0" :open="openFilter === 'diagnostics'" @update:open="openFilter = $event ? 'diagnostics' : null">
              <div class="tc-diag-popover">
                <label v-for="col in diagnosticColumns" :key="col.key" class="tc-diag-field">
                  <span>{{ col.label }}</span>
                  <select :aria-label="col.label" :value="filters[col.fields[0]!]" @change="updateFilters({...filters, [col.fields[0]!]: ($event.target as HTMLSelectElement).value})">
                    <option value="">{{ diagnosticAllLabels[col.key] || '全部' }}</option>
                    <option v-for="item in diagnosticOptions(col.group || '', col.fields[0]!)" :key="item.value" :value="item.value">{{ item.text }}{{ item.count != null ? ` (${item.count})` : '' }}</option>
                  </select>
                </label>
                <p v-if="diagnosticCoverage && !diagnosticCoverage.complete" class="tc-diag-hint" role="status">
                  已诊断 {{ diagnosticCoverage.ready.toLocaleString() }} / {{ diagnosticCoverage.total.toLocaleString() }} 项（其余历史未规范化）
                </p>
                <div class="list-filter-actions">
                  <button type="button" :disabled="!diagnosticCount" @click="clearDiagnostics">清除此列</button>
                  <button type="button" class="list-filter-primary" @click="openFilter = null">完成</button>
                </div>
              </div>
            </FilterPopover>
          </div>
          <TaskFiltersMenu :model-value="filters" :facets="facets" :open="openFilter === 'mobile'" @update:model-value="updateFilters" @update:open="openFilter = $event ? 'mobile' : null"/>
          <button v-if="activeFilters.length || hasTeamFilter" type="button" class="ui-link" @click="list.applyFilters({})">清除筛选</button>
          <button type="button" class="ui-link" @click="table?.resetColumns()">恢复列宽</button>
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
      <TaskTable ref="table" :filters="filters" :facets="facets" v-model:open-filter="openFilter" @update:filters="updateFilters" :items="items" :selected="selected" :loading="loading" :error="error" :busy="busy" @select="list.toggle" @select-page="list.togglePage" @detail="openDetail" @action="action" @batch="(id, round) => emit('batch', id, round)" @retry="list.refresh()"/>
      <ListPagination v-model:page="page" v-model:size="size" :pages="pages" :total="total" :busy="loading"/>
    </div>
  </section>
  <TaskDetail ref="detail" @refresh="changed"/>
</template>
<style>
.tc-diag-trigger {display:inline-flex;align-items:center}
.tc-diag-trigger .tc-column-filter-trigger {height:32px;min-height:32px;margin-left:0;padding:0 10px;border:1px solid var(--ui-color-border-strong,#cbd5e1);border-radius:6px;background:var(--ui-color-surface,#fff);color:var(--ui-color-text);font-size:12.5px;font-weight:500}
.tc-diag-trigger .tc-column-filter-trigger:hover,.tc-diag-trigger .tc-column-filter-trigger[data-state=open],.tc-diag-trigger .tc-column-filter-trigger.is-active {border-color:var(--ui-color-brand);background:var(--ui-color-brand-soft);color:var(--ui-color-brand-hover)}
.tc-diag-popover {display:grid;gap:10px}
.tc-diag-field {display:grid;gap:4px;font-size:12px;color:var(--ui-color-text-secondary)}
.tc-diag-hint {margin:0;color:var(--ui-color-text-muted);font-size:11.5px;line-height:1.45}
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
</style>
