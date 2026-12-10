<script setup lang="ts">
import ListCell from '../../components/ListCell.vue';
import TableState from '../../components/TableState.vue';
import { dateTimeLines } from '../../shared/time';
import type { HistoryRow } from './contracts';
import { historyLabels, ownership, sourceLabels } from './presentation';

defineProps<{
  items: readonly HistoryRow[];
  selected: ReadonlyMap<string, HistoryRow>;
  columnWidths: readonly number[];
  tableWidth: number;
  loading: boolean;
  error: string;
}>();
const emit = defineEmits<{ toggle: [row: HistoryRow, checked: boolean] }>();

type ValueTone = 'success' | 'active' | 'warning' | 'danger' | 'neutral';
function historyTone(value?: string): ValueTone {
  return ({
    available: 'success', reserved: 'active', used: 'active',
    replaced: 'warning', retired: 'neutral', disabled: 'neutral',
  } as Record<string, ValueTone>)[value || ''] || 'neutral';
}
function sourceColor(source: string) {
  return ({
    outlook: '#377dff', generic_api: '#7c5cf0', cloudflare_domain: '#e08a1e',
    icloud_hide: '#0e9aa7', email_butler: '#1f9d75',
  } as Record<string, string>)[source] || '#98a2b3';
}
</script>

<template>
  <div class="ui-table-scroll" tabindex="0" aria-label="历史子邮箱列表，可横向滚动">
    <table class="ui-table em-table" :style="{'--ui-table-width': `${tableWidth}px`}">
      <colgroup>
        <col v-for="(value, index) in columnWidths" :key="index" :style="{width: `${value}px`}">
      </colgroup>
      <thead><tr><slot name="header" /></tr></thead>
      <tbody>
        <tr v-for="row in items" :key="String(row.id)" :class="{'is-selected': selected.has(String(row.id))}">
          <td class="ui-col-check">
            <input
              type="checkbox"
              :aria-label="`选择历史子邮箱 ${row.email}`"
              :checked="selected.has(String(row.id))"
              @change="emit('toggle', row, ($event.target as HTMLInputElement).checked)"
            >
          </td>
          <td><ListCell :text="row.email" /></td>
          <td>
            <ListCell :text="row.parent_email || '—'" :secondary="`母资源 #${row.parent_id || '—'}`" />
          </td>
          <td>
            <ListCell :text="sourceLabels[row.source] || row.source">
              <span class="em-source">
                <i :style="{background: sourceColor(row.source)}" aria-hidden="true"></i>
                {{ sourceLabels[row.source] || row.source }}
              </span>
            </ListCell>
          </td>
          <td>
            <ListCell :text="historyLabels[row.state || ''] || row.state || '状态记录缺失'">
              <span class="em-tone" :class="`is-${historyTone(row.state)}`">
                <i aria-hidden="true"></i>
                {{ historyLabels[row.state || ''] || row.state || '状态记录缺失' }}
              </span>
            </ListCell>
          </td>
          <td><ListCell :text="ownership(row)" /></td>
          <td><ListCell v-bind="dateTimeLines(row.created_at)" /></td>
        </tr>
        <TableState
          v-if="!items.length"
          :colspan="7"
          :loading="loading"
          :error="error ? ' ' : ''"
          loading-title="正在读取历史子邮箱…"
          error-title="子邮箱历史加载失败"
          title="当前筛选下没有历史子地址"
          text="请从 Email Butler 等来源手动准备邮箱，再导入本地库存。"
        />
      </tbody>
    </table>
  </div>
</template>
