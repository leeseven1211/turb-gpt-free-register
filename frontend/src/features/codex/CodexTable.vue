<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import type { CodexFacets, CodexFilters as FilterValues, CodexRow } from '../../api/codex';
import type { AccountToolbarCapabilities } from '../accounts/accountToolbar';
import type { CodexAction } from './actions';
import MobileListTools from '../../components/MobileListTools.vue';
import ListCell from '../../components/ListCell.vue';
import ColumnResizer from '../../components/ColumnResizer.vue';
import TableState from '../../components/TableState.vue';
import { dateTimeLines } from '../../shared/time';
import CodexFilters from './CodexFilters.vue';
import CodexRowMenu from './CodexRowMenu.vue';
import { codexTableColumns, useCodexColumnWidths } from './columns';
import { credentialStatus, oauthStatus, planTone } from './presentation';

const props = defineProps<{
  items: CodexRow[];
  selected: Set<string>;
  filters: FilterValues;
  facets: CodexFacets;
  loading: boolean;
  error: string;
  busy: boolean;
  visible: boolean;
  openFilter: string | null;
  capabilities?: AccountToolbarCapabilities;
}>();
const emit = defineEmits<{
  select: [string, boolean];
  selectPage: [boolean];
  action: [CodexAction, CodexRow];
  retry: [];
  'update:filters': [FilterValues];
  'update:openFilter': [string | null];
}>();
const { widths, total, resize, resizeWithKeyboard, resetColumns } = useCodexColumnWidths();
const allChecked = computed(
  () => props.items.length > 0 && props.items.every((row) => props.selected.has(row.filename)),
);
const partial = computed(
  () => !allChecked.value && props.items.some((row) => props.selected.has(row.filename)),
);
const rows = computed(() => {
  // A credential may join several accounts, including identical display rows.
  // Keep every row; filename remains the shared selection/action identity.
  const occurrences = new Map<string, number>();
  return props.items.map((row) => {
    const identity = JSON.stringify([row.filename, row.sub2api_account_id ?? null]);
    const occurrence = occurrences.get(identity) ?? 0;
    occurrences.set(identity, occurrence + 1);
    return {
      row,
      key: JSON.stringify([identity, occurrence]),
      credential: credentialStatus(row),
      oauth: oauthStatus(row),
    };
  });
});
const openAction = ref<string | null>(null);
watch(
  () => props.visible,
  (value) => {
    if (!value) openAction.value = null;
  },
);
// A refreshed join result has no durable row identity beyond the credential.
watch(
  () => props.items,
  () => {
    openAction.value = null;
  },
);
function setActionOpen(key: string, open: boolean) {
  if (open) openAction.value = key;
  else if (openAction.value === key) openAction.value = null;
}
function action(kind: CodexAction, row: CodexRow) {
  if (props.busy) return;
  openAction.value = null;
  emit('action', kind, row);
}
function display(value: unknown) {
  return value == null || value === '' ? '—' : String(value);
}
defineExpose({ resetColumns });
</script>
<template>
  <MobileListTools
    container
    label="全选当前页 Codex 凭证"
    :checked="allChecked"
    :indeterminate="partial"
    :disabled="!items.length || busy"
    @change="emit('selectPage', $event)"
  />
  <div
    data-list-scroll
    class="ui-table-scroll cx-table-scroll"
    tabindex="0"
    aria-label="Codex 凭证列表，可横向滚动"
    :aria-busy="loading"
  >
    <table class="ui-table ui-table--sticky-end cx-table" :style="{ '--ui-table-width': `${total}px` }">
      <caption class="ui-sr-only">
        Codex 凭证，支持跨页选择
      </caption>
      <colgroup>
        <col v-for="(width, index) in widths" :key="index" :style="{ width: `${width}px` }" />
      </colgroup>
      <thead>
        <tr>
          <th scope="col" class="ui-col-check">
            <input
              type="checkbox"
              aria-label="全选当前页 Codex 凭证"
              :checked="allChecked"
              :indeterminate="partial"
              :disabled="!items.length || busy"
              @change="emit('selectPage', ($event.target as HTMLInputElement).checked)"
            />
          </th>
          <th v-for="(column, index) in codexTableColumns" :key="column.key" scope="col">
            <CodexFilters
              v-if="'fields' in column"
              :column="column"
              :model-value="filters"
              :facets="facets"
              :open="visible && openFilter === column.key"
              @update:model-value="emit('update:filters', $event)"
              @update:open="emit('update:openFilter', $event ? column.key : null)"
            />
            <span v-else>{{ column.label }}</span>
            <ColumnResizer
              :label="column.label"
              @start="resize(index + 1, $event)"
              @nudge="resizeWithKeyboard(index + 1, $event)"
            />
          </th>
          <th scope="col">操作</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="{ row, key, credential, oauth } in rows"
          :key="key"
          :class="{ 'is-selected': selected.has(row.filename) }"
        >
          <td class="ui-col-check cx-check" data-label="选择">
            <input
              type="checkbox"
              :aria-label="`选择凭证 ${row.filename}`"
              :checked="selected.has(row.filename)"
              :disabled="busy"
              @change="emit('select', row.filename, ($event.target as HTMLInputElement).checked)"
            />
          </td>
          <td class="cx-identity" data-label="邮箱 / 文件">
            <ListCell
              :text="row.email || row.filename"
              :secondary="row.email ? row.filename : undefined"
              :title="`${row.email || ''} · 文件：${row.filename}${row.archived ? ' · 已归档' : ''}`"
            />
            <div
              class="cx-mobile-summary"
              :title="[display(row.plan), credential.title, oauth.title].join('；')"
            >
              {{ [display(row.plan), credential.label, oauth.label].join(' · ') }}
            </div>
          </td>
          <td class="cx-workspace-name" data-label="空间名称">
            <ListCell :text="display(row.workspace_name)" />
          </td>
          <td class="cx-extra" data-label="Plan">
            <ListCell :text="display(row.plan)"
              ><span v-if="row.plan" class="ui-badge cx-badge" :class="`ui-badge--${planTone(row.plan)}`">{{
                row.plan
              }}</span
              ><template v-else>—</template></ListCell
            >
          </td>
          <td class="cx-extra" data-label="凭证状态">
            <ListCell :text="credential.label" :title="credential.title" :tone="credential.tone"
              ><span class="ui-badge cx-badge" :class="`ui-badge--${credential.tone}`">{{
                credential.label
              }}</span></ListCell
            >
          </td>
          <td class="cx-extra" data-label="OAuth 状态">
            <ListCell :text="oauth.label" :title="oauth.title" :tone="oauth.tone"
              ><span class="ui-badge cx-badge" :class="`ui-badge--${oauth.tone}`">{{
                oauth.label
              }}</span></ListCell
            >
          </td>
          <td class="cx-extra cx-account-id" data-label="Account ID">
            <ListCell
              :text="display(row.account_id)"
              :title="row.account_id ? String(row.account_id) : undefined"
            />
          </td>
          <td class="cx-extra" data-label="Sub2API ID">
            <ListCell :text="display(row.sub2api_account_id)" />
          </td>
          <td class="cx-extra ui-time" data-label="更新时间">
            <ListCell v-bind="dateTimeLines(row.mtime)" :title="display(row.mtime)" />
          </td>
          <td class="cx-extra ui-time" data-label="过期时间">
            <ListCell v-bind="dateTimeLines(row.expired)" :title="display(row.expired)" />
          </td>
          <td class="cx-actions" data-label="操作">
            <div class="ui-row-actions cx-row-actions">
              <button
                type="button"
                class="ui-link cx-direct-download"
                :data-codex-download="row.filename"
                :disabled="busy"
                @click="action('download', row)"
              >
                下载凭证
              </button>
              <CodexRowMenu
                :row="row"
                :open="visible && openAction === key"
                :busy="busy"
                :capabilities="capabilities"
                @update:open="setActionOpen(key, $event)"
                @action="action"
              />
            </div>
          </td>
        </tr>
        <TableState
          v-if="!items.length"
          :colspan="codexTableColumns.length + 2"
          :loading="loading"
          :error="error"
          loading-title="正在加载授权凭证"
          loading-text="正在同步 OAuth 与导出状态"
          error-title="凭证列表加载失败"
          title="没有匹配的凭证"
          text="可调整筛选条件，或清除全部筛选。"
          retry-label="重新加载"
          @retry="emit('retry')"
        />
      </tbody>
    </table>
  </div>
</template>
