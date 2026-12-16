<script setup lang="ts">
import { nextTick, ref, watch } from 'vue';
import type { TaskAction, TaskFilters, TaskId } from '../../api/tasks';
import TaskDetail from './detail/TaskDetail.vue';
import TaskFiltersMenu from './TaskFilters.vue';
import { filterColumns } from './filterDefinitions';
import TaskTable from './TaskTable.vue';
import ListPagination from '../../components/ListPagination.vue';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import { notifyToast, type NotifyFn } from '../../shared/toast';
import { ensureDiagnosticLabels } from '../../shared/diagnosticLabels';
import { useTaskList } from './useTaskList';
import { useTaskActions } from './useTaskActions';
import '../../styles/task-center.css';

const props = defineProps<{
  notify?: NotifyFn;
  confirm?: (message: string) => boolean | Promise<boolean>;
  openTeam?: (nav: unknown) => void;
}>();
const emit = defineEmits<{ batch: [string, string?]; changed: [] }>();
const list = useTaskList();
const {
  filters,
  page,
  size,
  pages,
  total,
  items,
  facets,
  selected,
  loading,
  error,
  visible,
  targetDraft,
  activeFilters,
  hasTeamFilter,
  filterChips,
} = list;
const detail = ref<InstanceType<typeof TaskDetail> | null>(null);
const table = ref<InstanceType<typeof TaskTable> | null>(null);
const { busy, skipped, selectedRows, counts, labels, action, bulk } = useTaskActions({
  list,
  refresh,
  changed: () => emit('changed'),
  notify: (message) => notifyToast(message, undefined, props.notify),
  confirm: props.confirm,
});
const openFilter = ref<string | null>(null);
const targetInput = ref<HTMLInputElement | null>(null);
watch(openFilter, (key) => {
  list.setFacetsVisible(
    key === 'mobile' || filterColumns.some((column) => column.key === key && column.kind === 'select'),
  );
});
function clearTargetSearch() {
  list.clearTargetSearch();
  targetInput.value?.focus();
}
function backToTeam() {
  if (!filters.team_id) return;
  props.openTeam?.({
    view: 'detail',
    team_id: filters.team_id,
    section: 'invitations',
  });
}
function openDetail(taskId: TaskId, runId?: TaskId | null, stepId?: string | null) {
  detail.value?.open(taskId, runId, stepId);
}
async function open(
  options: {
    filters?: Partial<TaskFilters>;
    taskId?: TaskId;
    runId?: TaskId | null;
    stepId?: string | null;
  } = {},
) {
  if (options.filters) {
    if (!options.taskId) detail.value?.close?.();
    list.applyFilters(options.filters);
  }
  if (options.taskId) {
    void ensureDiagnosticLabels().catch(() => {});
    await nextTick();
    openDetail(options.taskId, options.runId, options.stepId);
  }
}
function setVisible(value: boolean) {
  if (value) void ensureDiagnosticLabels().catch(() => {});
  if (!value) openFilter.value = null;
  list.setVisible(value);
}
function closeDetail() {
  detail.value?.close();
}
async function refresh(options: { metadata?: boolean } = {}) {
  // 其他业务页只标记列表待刷新，返回任务中心时统一读取。
  if (visible.value) await list.refresh(options);
}
function changed() {
  void refresh();
  emit('changed');
}
defineExpose({ open, refresh, closeDetail, setVisible });
</script>
<template>
  <section v-show="visible" class="tc-root" data-list-outer aria-label="统一任务中心">
    <div class="ui-list tc-workspace">
      <ListToolbar :filtered="activeFilters.length > 0 || hasTeamFilter">
        <span class="ui-list-count tc-count" role="status">{{ total.toLocaleString() }} 个任务</span>
        <div class="tc-target-search" role="search">
          <input
            ref="targetInput"
            type="search"
            :value="targetDraft"
            placeholder="搜索目标邮箱 / 账号..."
            aria-label="搜索任务目标"
            autocomplete="off"
            @input="list.onTargetInput(($event.target as HTMLInputElement).value)"
            @keydown.enter.prevent="list.commitTarget(targetDraft)"
            @keydown.esc.prevent="clearTargetSearch"
          />
          <button
            v-if="targetDraft"
            type="button"
            class="tc-target-search__clear"
            aria-label="清空目标搜索"
            title="清空目标搜索"
            @click="clearTargetSearch"
          >
            ×
          </button>
        </div>
        <span v-if="selectedRows.length" class="tc-selection" role="status"
          >已选 {{ selectedRows.length }} 项</span
        >
        <div v-if="selectedRows.length" class="tc-bulk-actions" role="group" aria-label="选中任务批量操作">
          <button
            v-for="kind in ['retry', 'cancel', 'terminate', 'delete'] as TaskAction[]"
            :key="kind"
            type="button"
            class="ui-button"
            :class="{ 'ui-button--danger': kind === 'delete' || kind === 'terminate' }"
            :disabled="busy || !counts[kind]"
            @click="bulk(kind)"
          >
            {{ labels[kind] }}{{ counts[kind] ? `（${counts[kind]}）` : '' }}
          </button>
        </div>
        <ListFilterSummary :items="filterChips" @remove="list.removeFilter" />
        <template #actions>
          <button v-if="filters.team_id" type="button" class="ui-button" @click="backToTeam">
            返回该 Team
          </button>
          <TaskFiltersMenu
            :model-value="filters"
            :facets="facets"
            :open="openFilter === 'mobile'"
            @update:model-value="list.updateFilters"
            @update:open="openFilter = $event ? 'mobile' : null"
          />
          <button
            v-if="activeFilters.length || hasTeamFilter"
            type="button"
            class="ui-link"
            @click="list.applyFilters({})"
          >
            清除筛选
          </button>
          <button type="button" class="ui-link tc-reset-columns" @click="table?.resetColumns()">
            恢复列宽
          </button>
          <button
            id="btnRefreshTasksV2"
            type="button"
            class="ui-button ui-refresh-button"
            :disabled="loading"
            @click="list.refresh()"
          >
            {{ loading ? '刷新中…' : '刷新' }}
          </button>
        </template>
      </ListToolbar>
      <div
        v-if="(error && items.length) || skipped.length"
        class="ui-list-feedback tc-feedback"
        :class="{ 'is-error': error && items.length }"
        :role="error && items.length ? 'alert' : 'status'"
      >
        <template v-if="error && items.length">
          <span>{{ error }}</span>
          <button type="button" class="ui-link" @click="list.refresh()">重试</button>
        </template>
        <div v-if="skipped.length" class="tc-skipped-feedback">
          <details>
            <summary>查看跳过原因</summary>
            <ul>
              <li v-for="item in skipped" :key="item.id">#{{ item.id }}：{{ item.message }}</li>
            </ul>
          </details>
          <button
            type="button"
            class="ui-link tc-feedback-dismiss"
            aria-label="关闭跳过原因"
            @click="skipped = []"
          >
            关闭
          </button>
        </div>
      </div>
      <TaskTable
        ref="table"
        :filters="filters"
        :facets="facets"
        v-model:open-filter="openFilter"
        @update:filters="list.updateFilters"
        :items="items"
        :selected="selected"
        :loading="loading"
        :error="error"
        :busy="busy"
        @select="list.toggle"
        @select-page="list.togglePage"
        @detail="openDetail"
        @action="action"
        @batch="(id, round) => emit('batch', id, round)"
        @retry="list.refresh()"
      />
      <ListPagination
        :page="page"
        :size="size"
        @update:page="list.setPage"
        @update:size="list.setSize"
        :pages="pages"
        :total="total"
        :busy="loading"
      />
    </div>
  </section>
  <TaskDetail ref="detail" @refresh="changed" />
</template>
<style src="./task-center.css"></style>
