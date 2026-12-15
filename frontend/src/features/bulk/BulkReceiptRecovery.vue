<script setup lang="ts">
import { computed, ref } from 'vue';
import type { BulkIntentRecord } from './contracts';
import { label, object, operationLabel } from './bulkDetailPresentation';

const props = defineProps<{
  pending: readonly BulkIntentRecord[] | null;
  disabled: boolean;
  recovering: boolean;
}>();
const emit = defineEmits<{ recover: [request?: BulkIntentRecord] }>();
const selectedKey = ref('');
const selected = computed(
  () => props.pending?.find((item) => item.storageKey === selectedKey.value) ?? props.pending?.[0],
);
const selectedIds = computed(() => {
  const body = selected.value?.body;
  const ids = object(body?.selection).target_ids ?? object(body?.source).ids;
  return Array.isArray(ids) ? ids : [];
});
const controls: Record<string, string> = {
  pause: '暂停',
  resume: '继续',
  cancel_not_started: '取消排队',
  request_stop: '停止执行',
};

function listLabel(ids: unknown[]) {
  const preview = ids
    .slice(0, 3)
    .map((id) => `#${id}`)
    .join('、');
  return ids.length > 3 ? `${preview} 等 ${ids.length} 个目标` : preview;
}
function receiptLabel({ path, body }: BulkIntentRecord) {
  const source = object(body.source),
    selection = object(body.selection);
  if (path === '/batches')
    return ['创建批次', body.name, body.selection_id && `名单 #${body.selection_id}`]
      .filter(Boolean)
      .join(' · ');
  if (path === '/selections') {
    const scope = Array.isArray(source.ids)
      ? listLabel(source.ids)
      : source.batch_id
        ? `批次 #${source.batch_id}`
        : '按筛选条件';
    return `固定名单 · ${operationLabel(object(body.operation).key)} · ${scope}`;
  }
  const batch = path.match(/^\/batches\/(\d+)\/(control|rounds)$/);
  if (!batch) return path;
  const round = source.round_id ?? object(body.scope).round_id;
  const scopes = [`批次 #${batch[1]}`, round && `轮次 #${round}`];
  if (batch[2] === 'control')
    return [...scopes, controls[String(body.action)] || body.action].filter(Boolean).join(' · ');
  const targets = Array.isArray(selection.target_ids) ? listLabel(selection.target_ids) : '';
  const states = Array.isArray(selection.states) ? selection.states.map(label).join('、') : '';
  const reasons = Array.isArray(selection.reason_codes) ? selection.reason_codes.join('、') : '';
  return [...scopes, '重跑', targets, states, reasons].filter(Boolean).join(' · ');
}
</script>
<template>
  <div v-if="pending === null || pending.length" class="bulk-notice bulk-recovery" data-bulk-recovery>
    <span role="status">{{
      pending === null ? '暂时无法读取待找回的请求。' : `有 ${pending.length} 个请求未收到回执，草稿已保留。`
    }}</span>
    <select
      v-if="pending && pending.length > 1"
      aria-label="待找回的请求"
      :value="selected?.storageKey"
      :disabled="disabled"
      @change="selectedKey = ($event.target as HTMLSelectElement).value"
    >
      <option v-for="(item, index) in pending" :key="item.storageKey" :value="item.storageKey">
        {{ index + 1 }}. {{ receiptLabel(item) }}
      </option>
    </select>
    <button type="button" class="jobs-tb-btn" :disabled="disabled" @click="emit('recover', selected)">
      {{ recovering ? '正在找回…' : '找回原请求' }}
    </button>
    <details v-if="pending && pending.length > 1 && selectedIds.length > 3">
      <summary>查看所选请求的完整名单（{{ selectedIds.length }} 个）</summary>
      <p>{{ selectedIds.map((id) => `#${id}`).join('、') }}</p>
    </details>
  </div>
</template>
<style scoped>
.bulk-recovery {
  display: flex;
  align-items: center;
  gap: 8px 12px;
  flex-wrap: wrap;
}
.bulk-recovery select {
  max-width: 100%;
  min-width: 0;
}
.bulk-recovery details {
  width: 100%;
}
.bulk-recovery details p {
  max-height: 9em;
  overflow: auto;
  margin: 4px 0 0;
}
</style>
