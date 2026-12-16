<script setup lang="ts">
import { computed } from 'vue';
import { useColumnWidths } from '../../shared/useColumnWidths';
import {
  emptyFilters,
  type Facets,
  type OperationTask,
  type TaskAction,
  type TaskFilters,
  type TaskId,
} from '../../api/tasks';
import TaskColumnFilter from './TaskColumnFilter.vue';
import { filterColumns } from './filterDefinitions';
import MobileListTools from '../../components/MobileListTools.vue';
import ListCell from '../../components/ListCell.vue';
import ColumnResizer from '../../components/ColumnResizer.vue';
import TableState from '../../components/TableState.vue';
import TaskResultCell from './TaskResultCell.vue';
import {
  canRetry,
  canStop,
  failureStageText,
  formatDateTime,
  formatDuration,
  isActive,
  label,
} from './presentation';
import {
  batchId,
  batchRound,
  stepText,
  stepTitle,
  targetPrimary,
  targetSecondary,
  taskTableColumnDefaults,
  taskTableColumns,
} from './taskTablePresentation';
import { taskListStatus } from './statusDisplay';
const props = withDefaults(
  defineProps<{
    items: OperationTask[];
    selected: Set<TaskId>;
    loading: boolean;
    error: string;
    busy: boolean;
    filters?: TaskFilters;
    facets?: Facets;
    openFilter?: string | null;
  }>(),
  { filters: emptyFilters, facets: () => ({}), openFilter: null },
);
const emit = defineEmits<{
  select: [TaskId, boolean];
  selectPage: [boolean];
  detail: [TaskId];
  action: [OperationTask, TaskAction];
  batch: [string, string?];
  retry: [];
  'update:filters': [TaskFilters];
  'update:openFilter': [string | null];
}>();
const allChecked = computed(
  () => props.items.length > 0 && props.items.every((item) => props.selected.has(item.id)),
);
const partial = computed(() => !allChecked.value && props.items.some((item) => props.selected.has(item.id)));
const rows = computed(() => props.items.map((task) => ({ task, ...taskListStatus(task) })));
const columns = taskTableColumns;
const timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
const { widths, resize, resizeWithKeyboard, resetColumns } = useColumnWidths({
  defaults: taskTableColumnDefaults,
  storageKey: 'turb_task_center_columns',
  min: 65,
  max: 800,
  savedMin: 40,
});

defineExpose({ resetColumns });
</script>
<template>
  <MobileListTools
    :breakpoint="680"
    label="全选当前页任务"
    :checked="allChecked"
    :indeterminate="partial"
    :disabled="!items.length"
    @change="emit('selectPage', $event)"
  />
  <div
    data-list-scroll
    class="ui-table-scroll tc-table-scroll"
    tabindex="0"
    aria-label="任务列表，可横向滚动"
    :aria-busy="loading"
  >
    <table
      class="ui-table ui-table--sticky-end ui-table--cards tc-table"
      :style="{ '--ui-table-width': `${widths.reduce((sum, n) => sum + n, 0)}px` }"
    >
      <caption class="ui-sr-only">
        任务中心列表，选择任务可批量操作
      </caption>
      <colgroup>
        <col v-for="(width, index) in widths" :key="index" :style="{ width: `${width}px` }" />
      </colgroup>
      <thead>
        <tr>
          <th
            v-for="(name, index) in columns"
            :key="name"
            scope="col"
            :class="{ 'ui-col-check': index === 0 }"
            :title="name === '创建 / 完成' ? `时间按 ${timezone} 显示` : undefined"
          >
            <input
              v-if="index === 0"
              type="checkbox"
              aria-label="全选当前页任务"
              :checked="allChecked"
              :indeterminate="partial"
              :disabled="!items.length"
              @change="emit('selectPage', ($event.target as HTMLInputElement).checked)"
            />
            <template v-else>
              <TaskColumnFilter
                v-if="index < columns.length - 1 && filterColumns[index - 1]"
                :column="filterColumns[index - 1]!"
                :model-value="filters"
                :facets="facets"
                :open="openFilter === filterColumns[index - 1]!.key"
                @update:model-value="emit('update:filters', $event)"
                @update:open="emit('update:openFilter', $event ? filterColumns[index - 1]!.key : null)"
              />
              <template v-else>{{ name }}</template>
              <ColumnResizer
                v-if="index < columns.length - 1"
                :label="name"
                @start="resize(index, $event)"
                @nudge="resizeWithKeyboard(index, $event)"
              />
            </template>
          </th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="{ task, execution, target } in rows"
          :key="task.id"
          :class="{ 'is-selected': selected.has(task.id) }"
        >
          <td data-label="选择" class="ui-col-check">
            <input
              type="checkbox"
              :checked="selected.has(task.id)"
              :aria-label="`选择任务 #${task.id}`"
              @change="emit('select', task.id, ($event.target as HTMLInputElement).checked)"
            />
          </td>
          <td data-label="ID">
            <button type="button" class="ui-link tc-task-id" @click="emit('detail', task.id)">
              #{{ task.id }}
            </button>
          </td>
          <td data-label="类型"><ListCell :text="label('task_type', task.task_type)" /></td>
          <td data-label="目标">
            <ListCell
              v-if="targetPrimary(task) || targetSecondary(task)"
              :text="targetPrimary(task) || '—'"
              :secondary="targetSecondary(task) || undefined"
              ><strong v-if="targetPrimary(task)">{{ targetPrimary(task) }}</strong
              ><span v-else class="tc-muted-placeholder">—</span></ListCell
            ><span v-else class="tc-muted-placeholder" aria-label="无目标">—</span>
          </td>
          <td data-label="执行状态">
            <span class="ui-badge tc-badge" :class="`ui-badge--${execution.tone}`" :title="execution.title">{{
              execution.label
            }}</span><span
              v-if="execution.secondary"
              class="tc-subline tc-cell-line"
              :title="execution.secondary"
              >{{ execution.secondary }}</span
            >
          </td>
          <td data-label="目标状态">
            <span
              v-if="target"
              class="ui-badge tc-badge"
              :class="`ui-badge--${target.tone}`"
              :title="target.title"
              >{{ target.label }}</span><span
              v-else
              class="tc-cell-line tc-muted-placeholder"
              aria-label="无额外目标状态"
              >—</span
            >
          </td>
          <td data-label="批次 / 触发">
            <ListCell
              :text="task.batch_title || task.batch_uuid || (batchId(task) ? '查看批次' : '单任务')"
              :secondary="label('trigger', task.trigger)"
              ><button
                v-if="batchId(task)"
                type="button"
                class="ui-link"
                @click="emit('batch', batchId(task), batchRound(task))"
              >
                {{ task.batch_title || task.batch_uuid || '查看批次' }}</button
              ><template v-else>{{ task.batch_title || task.batch_uuid || '单任务' }}</template></ListCell
            >
          </td>
          <td data-label="运行次数">
            <ListCell :text="`${task.run_count || 0} 次`" :secondary="`最近 #${task.last_run_no || '—'}`" />
          </td>
          <td data-label="当前步骤">
            <ListCell
              :text="stepText(task)"
              :secondary="formatDuration(task.duration_ms)"
              :title="stepTitle(task)"
              :tone="failureStageText(task) ? 'danger' : 'neutral'"
            />
          </td>
          <td data-label="创建 / 完成" class="ui-time">
            <ListCell
              :text="formatDateTime(task.created_at)"
              :secondary="formatDateTime(task.completed_at)"
            />
          </td>
          <td data-label="结果 / 错误"><TaskResultCell :task="task" /></td>
          <td data-label="操作">
            <div class="ui-row-actions tc-row-actions">
              <button type="button" class="ui-link" @click="emit('detail', task.id)">详情</button
              ><button
                v-if="canRetry(task)"
                type="button"
                class="ui-link"
                :disabled="busy"
                @click="emit('action', task, 'retry')"
              >
                重跑</button
              ><button
                v-if="canStop(task)"
                type="button"
                class="ui-link ui-link--danger"
                :disabled="busy"
                @click="emit('action', task, 'terminate')"
              >
                {{ task.status === 'queued' ? '取消' : '终止' }}</button
              ><button
                v-if="!isActive(task)"
                type="button"
                class="ui-link ui-link--danger"
                :disabled="busy"
                @click="emit('action', task, 'delete')"
              >
                删除
              </button>
            </div>
          </td>
        </tr>
        <TableState
          v-if="!items.length"
          :colspan="columns.length"
          :loading="loading"
          :error="error"
          loading-title="正在加载任务记录"
          loading-text="正在同步任务状态"
          error-title="任务列表加载失败"
          title="没有匹配的任务"
          text="可调整筛选条件，或清除筛选。"
          retry-label="重新加载"
          @retry="emit('retry')"
        />
      </tbody>
    </table>
  </div>
</template>
