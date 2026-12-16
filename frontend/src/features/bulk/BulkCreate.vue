<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue';
import type { BulkCreateDependencies, BulkDraft, BulkNavigation } from './contracts';
import { useBulkCreate } from './useBulkCreate';
import BulkScopeFilter from './BulkScopeFilter.vue';
import FilterCheckbox from '../../components/FilterCheckbox.vue';
import BulkCreateOperationStep from './BulkCreateOperationStep.vue';
import BulkCreateSettingsStep from './BulkCreateSettingsStep.vue';
import BulkCreateQueryTop from './BulkCreateQueryTop.vue';
import BulkCreateSidePanel from './BulkCreateSidePanel.vue';
import {
  selectedValues,
  textValue,
  type AccountFilterField,
  type AccountFilterKey,
} from '../accounts/filterDefinitions';
const props = withDefaults(
  defineProps<{
    navigation: BulkNavigation;
    deps: BulkCreateDependencies;
    seed?: BulkDraft | null;
    visible?: boolean;
  }>(),
  { visible: true },
);
const owner = useBulkCreate(props.deps);
const {
  draft,
  loading,
  creating,
  recovering,
  error,
  errorField,
  existingBatchId,
  operations,
  operation,
  concurrencyMax,
  pendingReceipts,
  count,
  scopeLabel,
  summary,
  hint,
  availabilityWarning,
  chips,
  needsRefresh,
} = owner;
const form = ref<HTMLFormElement>(),
  openFilter = ref('');
const disabled = computed(() => creating.value || recovering.value);
const columns = owner.accountFilters.filter((column) => !['email', 'date'].includes(column.key));
function value(event: Event) {
  return (event.target as HTMLInputElement).value;
}
function toggle(key: AccountFilterKey, entry: string, checked: boolean) {
  const next = new Set(selectedValues(draft.value.query, key));
  if (checked) next.add(entry);
  else next.delete(entry);
  owner.setQueryField(key as AccountFilterField, [...next]);
}
watch(
  () => [disabled.value, !!draft.value.source],
  ([blocked, fixed]) => {
    if (blocked || fixed) openFilter.value = '';
  },
);
watch(
  () => props.seed,
  (seed) => {
    if (seed) owner.applySeed(seed);
  },
  { immediate: true },
);
watch(
  () => props.visible,
  (visible) => {
    owner.setVisible(visible);
    if (!visible) openFilter.value = '';
  },
  { immediate: true },
);
watch(errorField, async (field) => {
  if (field) {
    await nextTick();
    const input = Array.from(
      form.value?.querySelectorAll<HTMLInputElement>('[name],[data-query],[data-query-filter]') || [],
    ).find((input) => (input.name || input.dataset.query || input.dataset.queryFilter) === field);
    input?.focus({ preventScroll: true });
  }
});
onMounted(() => {
  if (props.visible) void owner.initialize();
});
defineExpose({
  refresh: owner.refresh,
  recover: owner.recover,
  restoreSelectionRequest: owner.restoreSelectionRequest,
  setVisible: owner.setVisible,
  needsRefresh,
});
</script>
<template>
  <div v-if="loading && !operations.length" class="bulk-empty" role="status">正在读取操作和筛选配置…</div>
  <form
    v-else
    ref="form"
    data-bulk-create-form
    class="bulk-create-form"
    novalidate
    :aria-busy="disabled"
    @submit.prevent="owner.createBatch()"
  >
    <div class="bulk-create-main">
      <BulkCreateOperationStep
        :operations="operations"
        :selected-key="draft.operation_key"
        :availability-warning="availabilityWarning"
        :disabled="disabled"
        @select="owner.setOperation"
      />
      <section class="bulk-card bulk-create-card" data-bulk-account-scope>
        <div class="bulk-step-head">
          <span class="bulk-step-no">2</span>
          <div>
            <h3>账号范围</h3>
            <p class="bulk-section-note">与账号列表共用筛选条件，提交时锁定当前名单</p>
          </div>
          <button
            type="button"
            class="bulk-link"
            data-bulk-action="clear-filters"
            :disabled="disabled"
            @click="owner.clearFilters"
          >
            清空条件
          </button>
        </div>
        <div v-if="draft.source" class="bulk-source-banner">
          <span>{{
            draft.source.kind === 'ids' ? '使用已选账号' : `沿用批次 #${draft.source.batch_id} 的账号名单`
          }}</span>
          <button
            type="button"
            class="ui-button"
            data-bulk-action="use-query"
            :disabled="disabled"
            @click="owner.clearFilters"
          >
            改为按条件筛选
          </button>
        </div>
        <div v-show="!draft.source" data-bulk-filters>
          <BulkCreateQueryTop
            :query="draft.query"
            :disabled="disabled"
            v-model:open-filter="openFilter"
            @query-field="owner.setQueryField"
          />
          <div class="bulk-column-filters" aria-label="账号列筛选">
            <BulkScopeFilter
              v-for="column in columns"
              :key="column.key"
              :field="column.key"
              :label="column.label"
              v-model:current="openFilter"
              :disabled="disabled"
              :count="selectedValues(draft.query, column.key).length"
              :active="column.kind === 'text' && !!textValue(draft.query, column.key as AccountFilterField)"
            >
              <label v-if="column.kind === 'text'" class="bulk-field"
                >{{ column.label }}
                <input
                  :data-query-filter="column.key"
                  :value="textValue(draft.query, column.key as AccountFilterField)"
                  inputmode="numeric"
                  placeholder="输入账号 ID"
                  :disabled="disabled"
                  @input="owner.setQueryField(column.key as AccountFilterField, value($event))"
                />
              </label>
              <div v-else class="list-filter-options" role="group" :aria-label="column.label">
                <template v-for="group in owner.filterOptionGroups(column.key)" :key="group.key">
                  <p v-if="group.label" class="bulk-filter-group-title">{{ group.label }}</p>
                  <FilterCheckbox
                    v-for="entry in group.options"
                    :key="entry.value"
                    :query-key="column.key"
                    :value="entry.value"
                    :label="entry.label || entry.value"
                    :checked="selectedValues(draft.query, column.key).includes(entry.value)"
                    :disabled="disabled"
                    :count="column.key === 'promotion' ? entry.count : undefined"
                    @change="toggle(column.key, entry.value, $event)"
                  />
                </template>
                <span v-if="!owner.filterOptions(column.key).length" class="bulk-muted">暂无可用选项</span>
              </div>
            </BulkScopeFilter>
          </div>
          <div class="bulk-query-chips" data-query-chips aria-label="已选账号条件">
            <button
              v-for="chip in chips"
              :key="chip.key"
              type="button"
              class="bulk-filter-chip"
              :data-clear-query="chip.key"
              :aria-label="chip.removeLabel"
              :disabled="disabled"
              @click="owner.clearFilter(chip.key)"
            >
              {{ chip.label }}<span aria-hidden="true">×</span>
            </button>
            <span v-if="!chips.length && !draft.requiresScopeReview" class="bulk-filter-empty"
              >全部未归档账号</span
            >
          </div>
        </div>
      </section>
      <BulkCreateSettingsStep
        :name="draft.name"
        :max-concurrency="draft.max_concurrency"
        :concurrency-max="concurrencyMax"
        :disabled="disabled"
        :error-field="errorField"
        @update-field="owner.setDraftField"
      />
    </div>
    <BulkCreateSidePanel
      :summary="summary"
      :count="count"
      :has-source="!!draft.source"
      :hint="hint"
      :operation-label="operation?.label || draft.operation_key"
      :scope-label="scopeLabel"
      :max-concurrency="draft.max_concurrency"
      :error="error"
      :existing-batch-id="existingBatchId"
      :pending-receipts="pendingReceipts"
      :disabled="disabled"
      :recovering="recovering"
      :creating="creating"
      :operations-count="operations.length"
      @view-existing-batch="deps.callbacks.navigate('detail', { batch_id: $event })"
      @recover="owner.recover"
      @create-paused="owner.createBatch(true)"
    />
  </form>
</template>
<style scoped>
.bulk-filter-group-title {
  margin: 7px 0 2px;
  color: var(--ui-color-text-secondary);
  font-size: 11px;
  font-weight: 650;
}
.bulk-filter-group-title:first-child {
  margin-top: 0;
}
</style>
