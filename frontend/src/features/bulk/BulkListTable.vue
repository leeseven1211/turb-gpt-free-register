<script setup lang="ts">
import TableState from '../../components/TableState.vue';
import { stateTone, type BulkListRow } from './bulkListPresentation';

defineProps<{ rows: BulkListRow[]; stale: boolean; loading: boolean; error: string; filtered: boolean }>();
const emit = defineEmits<{
  open: [id: string, resultState?: string];
  report: [id: string];
}>();
</script>
<template>
  <table class="ui-table ui-table--sticky-end bl-table">
    <thead>
      <tr>
        <slot />
      </tr>
    </thead>
    <tbody>
      <tr v-for="row in rows" :key="row.id" :data-bulk-row="row.id">
        <td class="bl-col-name">
          <button
            type="button"
            class="ui-link bl-name"
            data-bulk-open
            :disabled="stale"
            :title="row.name"
            @click="emit('open', row.id)"
          >
            {{ row.name }}
          </button>
          <span class="bl-secondary" :title="`批次 #${row.id}`">#{{ row.id }}</span>
        </td>
        <td>
          <span class="bl-op-chip">{{ row.operation }}</span>
        </td>
        <td>
          <span class="ui-badge bl-status" :class="`ui-badge--${stateTone(row.state)}`">{{
            row.status
          }}</span>
        </td>
        <td data-bulk-progress>
          <template v-if="row.total !== null && row.done !== null">
            <span class="bl-progress-copy"
              >{{ row.done }} / {{ row.total }} <span>{{ row.percent }}%</span></span
            >
            <div
              class="bulk-multi-bar bl-progress-bar"
              role="progressbar"
              :aria-valuenow="row.percent ?? 0"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-label="`已结束 ${row.done} 个，共 ${row.total} 个`"
            >
              <span
                v-for="seg in row.segments"
                :key="seg.key"
                :class="`is-${seg.key}`"
                :style="{ width: seg.width }"
              ></span>
            </div>
          </template>
          <span v-else class="bl-secondary">{{ row.total === null ? '名单准备中' : '结果待汇总' }}</span>
        </td>
        <td>
          <div class="bl-results">
            <button
              type="button"
              class="bl-result is-success"
              data-bulk-result="success"
              :disabled="stale || !row.counts.success"
              @click="emit('open', row.id, 'success')"
            >
              成功 {{ row.known ? row.counts.success || 0 : '—' }}
            </button>
            <button
              v-if="row.known && row.partialCount > 0"
              type="button"
              class="bl-result is-partial"
              data-bulk-result="partial_success"
              :disabled="stale"
              @click="emit('open', row.id, 'partial_success')"
            >
              部分 {{ row.partialCount }}
            </button>
            <button
              type="button"
              class="bl-result is-failed"
              data-bulk-result="failed"
              :disabled="stale || !row.counts.failed"
              @click="emit('open', row.id, 'failed')"
            >
              失败 {{ row.known ? row.counts.failed || 0 : '—' }}
            </button>
          </div>
        </td>
        <td class="bl-date">{{ row.createdAt }}</td>
        <td>
          <div class="bl-row-actions">
            <button
              type="button"
              class="ui-link"
              data-bulk-detail-link
              :disabled="stale"
              @click="emit('open', row.id)"
            >
              详情
            </button>
            <button
              type="button"
              class="ui-link"
              data-bulk-report
              :disabled="stale"
              @click="emit('report', row.id)"
            >
              查看报告
            </button>
          </div>
        </td>
      </tr>
      <TableState
        v-if="!rows.length"
        :colspan="7"
        :loading="loading"
        :error="error ? ' ' : ''"
        loading-title="正在加载批次…"
        error-title="暂时无法读取批次"
        :title="filtered ? '没有匹配的批次' : '还没有批次'"
        text="选择操作和账号范围，即可集中执行与追踪结果。"
      />
    </tbody>
  </table>
</template>
