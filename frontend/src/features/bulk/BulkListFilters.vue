<script setup lang="ts">
import { ref, watch } from 'vue';
import FilterPopover from '../../components/FilterPopover.vue';
import type { BulkNavigation } from './contracts';
import type { BulkListFilter } from './useBulkList';
import { operations, states } from './bulkListPresentation';

const props = defineProps<{ navigation: BulkNavigation; view: BulkNavigation['view'] }>();
const emit = defineEmits<{
  apply: [filters: Partial<Record<BulkListFilter, string>>];
  remove: [key: string];
}>();
const openFilter = ref<string | null>(null), draftSearch = ref('');
watch(
  () => props.navigation.q,
  (value) => {
    draftSearch.value = value || '';
  },
  { immediate: true },
);
watch(
  () => props.view,
  () => {
    openFilter.value = null;
  },
);
function removeFilter(key: string) {
  emit('remove', key);
}
function filter(key: BulkListFilter, value: string) {
  emit('apply', { [key]: value });
}
function chooseFilter(key: BulkListFilter, value: string, event: MouseEvent) {
  if (event.detail <= 0) return;
  filter(key, value);
  openFilter.value = null;
}
function search() {
  emit('apply', { q: draftSearch.value.trim() });
  openFilter.value = null;
}
defineExpose({ close: () => { openFilter.value = null; } });
</script>
<template>
<th class="bl-col-name">
  <FilterPopover
    label="批次名称或编号"
    trigger-label="批次"
    :active="!!navigation.q"
    :summary="navigation.q"
    :open="openFilter === 'q'"
    @update:open="openFilter = $event ? 'q' : null"
    ><form class="bl-filter-fields" @submit.prevent="search">
      <label
        >名称或批次号<input
          v-model="draftSearch"
          type="search"
          placeholder="搜索批次名称或编号"
          autocomplete="off"
      /></label>
      <div class="list-filter-actions">
        <button type="button" :disabled="!navigation.q && !draftSearch" @click="removeFilter('q'); openFilter = null">清除此列</button
        ><button class="list-filter-primary" type="submit">完成</button>
      </div>
    </form></FilterPopover
  >
</th>
<th>
  <FilterPopover
    label="操作类型"
    :active="!!navigation.operation"
    :summary="operations[navigation.operation || ''] || navigation.operation"
    :open="openFilter === 'operation'"
    @update:open="openFilter = $event ? 'operation' : null"
    ><fieldset class="list-filter-options">
      <legend class="ui-sr-only">操作类型</legend>
      <label class="list-filter-option"
        ><input
          type="radio"
          name="bulk-list-operation"
          value=""
          :checked="!navigation.operation"
          @change="filter('operation', '')"
          @click="chooseFilter('operation', '', $event)"
        />全部操作</label
      ><label class="list-filter-option" v-for="(label, key) in operations" :key="key"
        ><input
          type="radio"
          name="bulk-list-operation"
          :value="key"
          :checked="navigation.operation === key"
          @change="filter('operation', key)"
          @click="chooseFilter('operation', key, $event)"
        />{{ label }}</label
      >
    </fieldset>
    <div class="list-filter-actions">
      <button type="button" :disabled="!navigation.operation" @click="removeFilter('operation'); openFilter = null">清除此列</button>
      <button type="button" class="list-filter-primary" @click="openFilter = null">完成</button>
    </div></FilterPopover
  >
</th>
<th>
  <FilterPopover
    label="状态"
    :active="!!navigation.state"
    :summary="states[navigation.state || ''] || navigation.state"
    :open="openFilter === 'state'"
    @update:open="openFilter = $event ? 'state' : null"
    ><fieldset class="list-filter-options">
      <legend class="ui-sr-only">运行状态</legend>
      <label class="list-filter-option"
        ><input
          type="radio"
          name="bulk-list-state"
          value=""
          :checked="!navigation.state"
          @change="filter('state', '')"
          @click="chooseFilter('state', '', $event)"
        />全部状态</label
      ><label class="list-filter-option" v-for="(label, key) in states" :key="key"
        ><input
          type="radio"
          name="bulk-list-state"
          :value="key"
          :checked="navigation.state === key"
          @change="filter('state', key)"
          @click="chooseFilter('state', key, $event)"
        />{{ label }}</label
      >
    </fieldset>
    <div class="list-filter-actions">
      <button type="button" :disabled="!navigation.state" @click="removeFilter('state'); openFilter = null">清除此列</button>
      <button type="button" class="list-filter-primary" @click="openFilter = null">完成</button>
    </div></FilterPopover
  >
</th>
<th>完成进度</th>
<th>当前结果</th>
<th>
  <FilterPopover
    label="创建时间"
    :active="!!(navigation.created_from || navigation.created_to)"
    :summary="`${navigation.created_from || '不限'} 至 ${navigation.created_to || '不限'}`"
    :open="openFilter === 'date'"
    @update:open="openFilter = $event ? 'date' : null"
    ><div class="bl-filter-fields">
      <label
        >开始日期<input
          type="date"
          :value="navigation.created_from"
          @change="filter('created_from', ($event.target as HTMLInputElement).value)"
          @keydown.enter.prevent="openFilter = null" /></label
      ><label
        >截止日期<input
          type="date"
          :value="navigation.created_to"
          @change="filter('created_to', ($event.target as HTMLInputElement).value)"
          @keydown.enter.prevent="openFilter = null" /></label
      ><div class="list-filter-actions"><button type="button" :disabled="!(navigation.created_from || navigation.created_to)" @click="removeFilter('date'); openFilter = null">清除此列</button><button type="button" class="list-filter-primary" @click="openFilter = null">完成</button></div>
    </div></FilterPopover
  >
</th>
<th>操作</th>
</template>
<style scoped src="./bulk-list-filters.css"></style>
