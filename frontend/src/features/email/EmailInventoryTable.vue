<script setup lang="ts">
import ListCell from '../../components/ListCell.vue';
import ListResult from '../../components/ListResult.vue';
import TableState from '../../components/TableState.vue';
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger } from 'reka-ui';
import { dateTimeLines, formatDateTime } from '../../shared/time';
import { credentials, keyOf, reasonSummary, sourceLabels, statusLabels, usageLabels } from './presentation';
import type { EmailIdentity, EmailRow } from './contracts';

defineProps<{
  items: EmailRow[];
  selected: ReadonlyMap<string, EmailIdentity>;
  columnWidths: readonly number[];
  tableWidth: number;
  busy: boolean;
  loading: boolean;
  error: string;
  openAction: string | null;
}>();
const emit = defineEmits<{
  toggle: [row: EmailRow, checked: boolean];
  copy: [row: EmailRow];
  action: [row: EmailRow, action: string];
  'update:openAction': [value: string | null];
}>();
const note = (row: EmailRow) => row.service_sync_error || row.note || row.disabled_reason || '';
type ValueTone = 'success' | 'active' | 'warning' | 'danger' | 'neutral';
const moreActions = { available: '恢复可用', disabled: '停用', failed: '标失败' } as const;
function statusTone(value?: string): ValueTone {
  return (
    (
      {
        available: 'success',
        used: 'active',
        pending_sync: 'warning',
        replaced: 'warning',
        failed: 'danger',
      } as Record<string, ValueTone>
    )[value || ''] || 'neutral'
  );
}
function usageTone(value?: string): ValueTone {
  return (
    (
      {
        available: 'success',
        used_unbound: 'active',
        bound: 'active',
        pending_sync: 'warning',
        replaced: 'warning',
        failed: 'danger',
      } as Record<string, ValueTone>
    )[value || ''] || 'neutral'
  );
}
function credentialTone(row: EmailRow): ValueTone {
  const text = credentials(row).text;
  return text.includes('缺少') ? 'danger' : text.includes('已配置') ? 'success' : 'neutral';
}
function usageAccount(row: EmailRow) {
  return row.registered_account_id == null || !['bound', 'replaced'].includes(row.usage_state || '')
    ? ''
    : row.usage_state === 'replaced'
      ? `旧址关联 · 账号 #${row.registered_account_id}`
      : `账号 #${row.registered_account_id}`;
}
function sourceColor(source: string) {
  return (
    (
      {
        outlook: '#377dff',
        generic_api: '#7c5cf0',
        cloudflare_domain: '#e08a1e',
        icloud_hide: '#0e9aa7',
        email_butler: '#1f9d75',
      } as Record<string, string>
    )[source] || '#98a2b3'
  );
}
function actionsFor(row: EmailRow) {
  return Object.entries(moreActions).filter(([status]) => status !== row.status);
}
function runMore(row: EmailRow, status: string) {
  emit('update:openAction', null);
  emit('action', row, status);
}
function activity(row: EmailRow) {
  return row.last_activity_at || row.used_at || row.updated_at || row.created_at;
}
function activityDetail(row: EmailRow) {
  return `${row.used_at ? '最近使用' : row.last_activity_at ? '最近更新' : '导入时间'}：${formatDateTime(activity(row))}${row.synced_at ? `\n同步：${formatDateTime(row.synced_at)}` : ''}`;
}
</script>
<template>
  <table class="ui-table ui-table--sticky-end em-table" :style="{ '--ui-table-width': `${tableWidth}px` }">
    <colgroup>
      <col v-for="(value, index) in columnWidths" :key="index" :style="{ width: `${value}px` }" />
    </colgroup>
    <slot name="head" />
    <tbody>
      <tr v-for="row in items" :key="keyOf(row)" :class="{ 'is-selected': selected.has(keyOf(row)) }">
        <td class="ui-col-check">
          <input
            type="checkbox"
            :aria-label="`选择邮箱 ${row.email}`"
            :checked="selected.has(keyOf(row))"
            @change="emit('toggle', row, ($event.target as HTMLInputElement).checked)"
          />
        </td>
        <td><ListCell :text="row.email" :secondary="row.remote_label || undefined" /></td>
        <td>
          <ListCell :text="sourceLabels[row.source] || row.source">
            <span class="em-source"
              ><i :style="{ background: sourceColor(row.source) }" aria-hidden="true"></i
              >{{ sourceLabels[row.source] || row.source }}</span
            >
          </ListCell>
        </td>
        <td>
          <ListCell :text="statusLabels[row.status || ''] || row.status || '状态记录缺失'">
            <span class="em-tone" :class="`is-${statusTone(row.status)}`"
              ><i aria-hidden="true"></i
              >{{ statusLabels[row.status || ''] || row.status || '状态记录缺失' }}</span
            >
          </ListCell>
        </td>
        <td>
          <ListResult
            v-if="row.usage_detail"
            :data-email-usage-detail="row.usage_state"
            :label="
              usageLabels[row.usage_state || row.status || ''] ||
              row.usage_state ||
              row.status ||
              '状态记录缺失'
            "
            :secondary="usageAccount(row)"
            :title="row.usage_detail"
            :tone="usageTone(row.usage_state || row.status)"
          >
            <template #details>{{ row.usage_detail }}</template>
          </ListResult>
          <ListCell
            v-else
            :text="
              usageLabels[row.usage_state || row.status || ''] ||
              row.usage_state ||
              row.status ||
              '状态记录缺失'
            "
            :secondary="usageAccount(row)"
          >
            <span class="em-tone" :class="`is-${usageTone(row.usage_state || row.status)}`"
              ><i aria-hidden="true"></i
              >{{
                usageLabels[row.usage_state || row.status || ''] ||
                row.usage_state ||
                row.status ||
                '状态记录缺失'
              }}</span
            >
          </ListCell>
        </td>
        <td>
          <ListResult
            :label="credentials(row).text"
            :title="credentials(row).detail"
            :tone="credentialTone(row)"
          >
            <template #details>{{ credentials(row).detail }}</template>
          </ListResult>
        </td>
        <td>
          <ListResult
            v-bind="{
              label: dateTimeLines(activity(row)).text,
              secondary: dateTimeLines(activity(row)).secondary,
            }"
            :title="activityDetail(row)"
          >
            <template #details>{{ activityDetail(row) }}</template>
          </ListResult>
        </td>
        <td>
          <ListResult
            v-if="note(row)"
            data-email-note
            :label="reasonSummary(row)"
            :title="note(row)"
            :tone="row.service_sync_error ? 'danger' : 'neutral'"
          >
            <template #details>{{ note(row) }}</template>
          </ListResult>
          <ListCell v-else text="—" />
        </td>
        <td>
          <div class="ui-row-actions em-row-actions">
            <button class="ui-link" :disabled="busy" @click="emit('copy', row)">复制素材</button>
            <button class="ui-link ui-link--danger" :disabled="busy" @click="emit('action', row, 'delete')">
              删除
            </button>
            <PopoverRoot
              v-if="!['replaced', 'pending_sync'].includes(row.status || '')"
              :open="openAction === keyOf(row)"
              :modal="false"
              @update:open="emit('update:openAction', $event ? keyOf(row) : null)"
            >
              <PopoverTrigger as-child>
                <button
                  type="button"
                  class="ui-link"
                  :disabled="busy"
                  :aria-label="`更多邮箱操作 ${row.email}`"
                >
                  更多
                </button>
              </PopoverTrigger>
              <PopoverPortal>
                <PopoverContent
                  class="em-row-menu"
                  :aria-label="`${row.email} 的更多操作`"
                  side="bottom"
                  align="end"
                  :side-offset="6"
                  :collision-padding="10"
                  hide-when-detached
                  @open-auto-focus.prevent
                >
                  <button
                    v-for="[status, label] in actionsFor(row)"
                    :key="status"
                    type="button"
                    :class="{ 'is-danger': status === 'failed' }"
                    :disabled="busy"
                    @click="runMore(row, status)"
                  >
                    {{ label }}
                  </button>
                </PopoverContent>
              </PopoverPortal>
            </PopoverRoot>
          </div>
        </td>
      </tr>
      <TableState
        v-if="!items.length"
        :colspan="9"
        :loading="loading"
        :error="error ? ' ' : ''"
        loading-title="正在加载邮箱资源…"
        error-title="邮箱资源加载失败"
        title="暂无邮箱资源"
        text="调整筛选条件或导入新的邮箱资源。"
      />
    </tbody>
  </table>
</template>
