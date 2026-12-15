<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import type { FacetOption } from '../../api/tasks';
import { selectedTaskTypes } from './filterDefinitions';
import { taskTypeGroups } from './taskTypeGroups';

const props = defineProps<{ value: string; facets: FacetOption[] }>();
const emit = defineEmits<{ apply: [value: string] }>();
const applied = computed(() => selectedTaskTypes(props.value));
const draft = ref<string[]>([]);
const search = ref('');
const browsing = computed(() => !search.value.trim());
const groups = computed(() => taskTypeGroups(props.facets, [...applied.value, ...draft.value], search.value));
const category = ref('');
const current = computed(() => groups.value.find((group) => group.key === category.value) || groups.value[0]);
const visibleGroups = computed(() => (browsing.value && current.value ? [current.value] : groups.value));

watch(
  applied,
  (types) => {
    draft.value = [...types];
    category.value =
      taskTypeGroups(props.facets, types).find((group) =>
        group.options.some((option) => option.value === types[0]),
      )?.key || '';
  },
  { immediate: true },
);

function selectedCount(options: readonly { value: string }[]) {
  return options.filter((option) => draft.value.includes(option.value)).length;
}

function toggleGroup(options: readonly { value: string }[]) {
  const values = options.map((option) => option.value);
  draft.value =
    selectedCount(options) === options.length
      ? draft.value.filter((value) => !values.includes(value))
      : [...new Set([...draft.value, ...values])];
}
</script>

<template>
  <form class="tc-type-filter" @submit.prevent="emit('apply', draft.join(','))">
    <input
      v-model="search"
      aria-label="搜索任务类型"
      placeholder="搜索类型名称或代码"
      type="search"
      autocomplete="off"
    />
    <div class="tc-type-body" :class="{ 'is-searching': !browsing }">
      <div v-if="browsing" class="tc-type-categories" role="group" aria-label="任务分类">
        <button
          v-for="group in groups"
          :key="group.key"
          type="button"
          :aria-pressed="group.key === current?.key"
          @click="category = group.key"
        >
          {{ group.label }}
          <span v-if="selectedCount(group.options)" :aria-label="`已选 ${selectedCount(group.options)} 项`">{{
            selectedCount(group.options)
          }}</span>
        </button>
      </div>
      <div class="tc-type-results">
        <p v-if="!visibleGroups.length" role="status">没有匹配的任务类型</p>
        <section v-for="group in visibleGroups" :key="group.key" :aria-label="group.label">
          <div class="tc-type-heading">
            <h3>{{ group.label }}</h3>
            <button v-if="browsing" class="ui-link" type="button" @click="toggleGroup(group.options)">
              {{ selectedCount(group.options) === group.options.length ? '取消全选本组' : '全选本组' }}
            </button>
          </div>
          <div class="tc-type-options">
            <label
              v-for="option in group.options"
              :key="option.value"
              class="tc-filter-option"
              :title="option.value"
            >
              <input v-model="draft" type="checkbox" :value="option.value" />
              <span class="tc-filter-option-label">{{ option.label }}</span>
              <span v-if="option.count != null" class="tc-filter-option-count">{{ option.count }}</span>
            </label>
          </div>
        </section>
      </div>
    </div>
    <div class="tc-filter-footer">
      <span role="status">{{ draft.length ? `已选 ${draft.length} 种类型` : '全部类型' }}</span>
      <button type="button" :disabled="!draft.length" @click="draft = []">清空选择</button>
      <button type="submit">应用筛选</button>
    </div>
  </form>
</template>

<style scoped>
.tc-type-filter {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
  margin: 0;
}
.tc-type-body {
  display: grid;
  grid-template-columns: 140px minmax(0, 1fr);
  min-height: 0;
  height: 300px;
}
.tc-type-categories,
.tc-type-results {
  min-height: 0;
  min-width: 0;
  overflow: auto;
  overscroll-behavior: contain;
}
.tc-type-categories {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 2px 8px 2px 2px;
  border-right: 1px solid var(--ui-color-border);
}
.tc-type-categories button {
  display: flex;
  align-items: center;
  gap: 6px;
  justify-content: space-between;
  padding: 7px 10px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--ui-color-text-secondary);
  text-align: left;
}
.tc-type-categories button:hover {
  background: var(--ui-color-surface-subtle);
}
.tc-type-categories button[aria-pressed='true'] {
  background: var(--ui-color-brand-soft);
  color: var(--ui-color-brand);
  font-weight: 650;
}
.tc-type-categories button span {
  font-variant-numeric: tabular-nums;
  color: var(--ui-color-brand);
}
.tc-type-results {
  padding: 2px 2px 2px 14px;
}
.tc-type-results section + section {
  margin-top: 14px;
}
.tc-type-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.tc-type-heading h3 {
  margin: 0;
  font-size: 13px;
}
.tc-type-heading button {
  padding: 4px 6px;
  border: 0;
  border-radius: 4px;
  background: transparent;
  color: var(--ui-color-brand);
}
.tc-type-options {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 3px 8px;
}
.tc-type-options label {
  color: var(--ui-color-text);
}
.tc-type-options label:has(input:checked) {
  color: var(--ui-color-brand);
}
.is-searching {
  grid-template-columns: minmax(0, 1fr);
}
.is-searching .tc-type-results {
  padding-left: 2px;
}
.tc-type-filter .tc-filter-footer {
  margin: 0;
}
.tc-filter-footer span {
  margin-right: auto;
  color: var(--ui-color-text-secondary);
}
@media (max-width: 600px) {
  .tc-type-body {
    display: flex;
    flex-direction: column;
    height: 290px;
  }
  .tc-type-categories {
    flex-shrink: 0;
    flex-direction: row;
    padding: 2px 2px 8px;
    border: 0;
    border-bottom: 1px solid var(--ui-color-border);
  }
  .tc-type-categories button {
    flex: none;
    min-height: 40px;
  }
  .tc-type-results {
    padding: 8px 2px 2px;
  }
}
@media (max-width: 440px) {
  .tc-type-options {
    grid-template-columns: minmax(0, 1fr);
  }
}
@media (max-height: 460px) {
  .tc-type-filter {
    flex-shrink: 0;
  }
  .tc-type-body {
    height: 200px;
  }
}
</style>
