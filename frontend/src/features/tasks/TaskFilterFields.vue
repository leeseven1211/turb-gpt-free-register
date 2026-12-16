<script setup lang="ts">
import FilterRadio from '../../components/FilterRadio.vue';
import { computed, ref, useId, watch } from 'vue';
import type { Facets, TaskFilters } from '../../api/tasks';
import { clearColumnFilter, filterSummary, isFilterActive, type FilterColumn } from './filterDefinitions';
import { label, labels } from './presentation';
import TaskTypeFilter from './TaskTypeFilter.vue';

const props = defineProps<{ column: FilterColumn; modelValue: TaskFilters; facets: Facets }>();
const emit = defineEmits<{ 'update:modelValue': [TaskFilters]; done: [] }>();
const fieldId = useId();
const optionSearch = ref('');
const field = computed(() => props.column.fields[0]!);
const selected = computed(() => props.modelValue[field.value]);
watch(
  () => props.column.key,
  () => {
    optionSearch.value = '';
  },
);
const allLabels: Record<string, string> = {
  task_type: '全部类型',
  status: '全部状态',
  target_status: '全部目标状态',
  run_count: '全部次数',
  stage: '全部步骤',
};
const statusOptionLabels: Record<string, string> = { stopping: '请求停止', cancelling: '请求取消' };
const options = computed(() => {
  const group = props.column.group || '';
  const source = props.facets[group] || [];
  const facets = new Map(source.map((item) => [item.value, item]));
  const values = new Set([
    ...Object.keys(labels[group] || {}),
    ...source.map((item) => item.value),
    ...(selected.value ? [selected.value] : []),
  ]);
  const visibleStatuses = [
    'queued',
    'running',
    'waiting',
    'stopping',
    'cancelling',
    'settling',
    'success',
    'partial_success',
    'failed',
    'deactivated',
    'unsupported',
    'interrupted',
    'stopped',
    'cancelled',
  ];
  return [...values]
    .filter(
      (value) =>
        !!value && (group !== 'status' || visibleStatuses.includes(value) || value === selected.value),
    )
    .map((value) => ({
      value,
      text:
        (group === 'status' && statusOptionLabels[value]) ||
        facets.get(value)?.label ||
        (value.includes(',')
          ? filterSummary(props.column, { ...props.modelValue, [field.value]: value }, props.facets)
          : label(group, value)),
      count: facets.get(value)?.count,
    }));
});
const filteredOptions = computed(() => {
  const q = optionSearch.value.trim().toLowerCase();
  if (!q) return options.value;
  return options.value.filter((item) => `${item.text} ${item.value}`.toLowerCase().includes(q));
});

function update(key: keyof TaskFilters, value: string) {
  emit('update:modelValue', { ...props.modelValue, [key]: value });
}
function clear() {
  emit('update:modelValue', clearColumnFilter(props.column, props.modelValue));
  emit('done');
}
</script>

<template>
  <TaskTypeFilter
    v-if="column.key === 'type'"
    :value="modelValue.type"
    :facets="facets.task_type || []"
    @apply="
      (value) => {
        update('type', value);
        emit('done');
      }
    "
  />
  <form v-else class="tc-filter-fields" @submit.prevent="emit('done')">
    <div v-if="column.kind === 'search'" class="tc-filter-field">
      <label :for="`${fieldId}-search`">{{ column.key === 'task_id' ? '任务 ID' : column.label }}</label>
      <input
        :id="`${fieldId}-search`"
        :value="selected"
        type="search"
        :inputmode="column.key === 'task_id' ? 'numeric' : undefined"
        :placeholder="column.placeholder"
        @input="update(field, ($event.target as HTMLInputElement).value)"
      />
    </div>
    <template v-else-if="column.kind === 'select'">
      <input
        v-if="options.length > 8"
        v-model="optionSearch"
        type="search"
        class="list-filter-search"
        :aria-label="`搜索${column.label}选项`"
        placeholder="筛选选项..."
        autocomplete="off"
      />
      <div class="tc-filter-options" role="radiogroup" :aria-label="column.label">
        <FilterRadio
          v-if="!optionSearch.trim()"
          class="tc-filter-option"
          :class="{ 'is-selected': !selected }"
          :name="fieldId"
          value=""
          :label="allLabels[column.group || ''] || '全部'"
          :checked="!selected"
          @change="update(field, $event)"
          @done="emit('done')"
        />
        <FilterRadio
          v-for="item in filteredOptions"
          :key="item.value"
          class="tc-filter-option"
          :class="{ 'is-selected': selected === item.value }"
          :name="fieldId"
          :value="item.value"
          :label="item.text"
          :count="item.count"
          :checked="selected === item.value"
          @change="update(field, $event)"
          @done="emit('done')"
        />
        <p v-if="!filteredOptions.length" class="tc-filter-hint">没有匹配的选项</p>
      </div>
    </template>
    <div v-else class="tc-filter-date-range">
      <p class="tc-filter-hint">按创建日期筛选任务。</p>
      <div class="tc-filter-field">
        <label :for="`${fieldId}-from`">创建日期起</label>
        <input
          :id="`${fieldId}-from`"
          :value="modelValue.created_from"
          type="date"
          @input="update('created_from', ($event.target as HTMLInputElement).value)"
        />
      </div>
      <div class="tc-filter-field">
        <label :for="`${fieldId}-to`">创建日期止</label>
        <input
          :id="`${fieldId}-to`"
          :value="modelValue.created_to"
          type="date"
          @input="update('created_to', ($event.target as HTMLInputElement).value)"
        />
      </div>
    </div>
    <div class="tc-filter-footer">
      <button type="button" class="ui-link" :disabled="!isFilterActive(column, modelValue)" @click="clear">
        清除此列
      </button>
      <button type="submit" class="ui-button">完成</button>
    </div>
  </form>
</template>
