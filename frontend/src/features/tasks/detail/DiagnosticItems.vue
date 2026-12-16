<script setup lang="ts">
import type { DiagnosticDetailRef, TaskId } from '../../../api/tasks';
import { optionalTaskId } from '../../../api/taskIds';
import { label } from '../presentation';
import { reasonLabel } from '../diagnostic';
import { useDiagnosticItems } from './useDiagnosticItems';

const props = defineProps<{ detailRef: DiagnosticDetailRef }>();
const emit = defineEmits<{ child: [TaskId, TaskId | null] }>();
const { loading, error, page, setOpen, retry, previous, next } = useDiagnosticItems(() => props.detailRef);

function child(item: Record<string, unknown>) {
  const id = optionalTaskId(item.task_id);
  if (id) emit('child', id, optionalTaskId(item.run_id));
}

function toggle(event: Event) {
  setOpen((event.target as HTMLDetailsElement).open);
}
</script>
<template>
  <details @toggle="toggle">
    <summary>查看完整逐项结果</summary>
    <p v-if="error" role="alert">{{ error }} <button type="button" @click="retry">重试</button></p>
    <p v-if="loading" role="status">正在读取逐项结果…</p>
    <template v-if="page">
      <p>
        共 {{ page.total }} 项，当前 {{ page.total ? page.offset + 1 : 0 }}–{{
          page.offset + page.items.length
        }}
      </p>
      <ul>
        <li v-for="(item, index) in page.items" :key="index">
          <button v-if="item.task_id" type="button" class="ui-link" @click="child(item)">
            任务 #{{ item.task_id }}<template v-if="item.run_id"> · 运行 #{{ item.run_id }}</template>
          </button>
          <span v-else>项目 {{ item.key || item.member_id || page.offset + index + 1 }}</span>
          · {{ label('status', item.status || item.execution_status) }}
          <template v-if="item.reason_code || item.error_code">
            · {{ reasonLabel(String(item.reason_code || item.error_code)) }}</template
          >
          <details>
            <summary>原始明细</summary>
            <pre>{{ JSON.stringify(item, null, 2) }}</pre>
          </details>
        </li>
      </ul>
      <button type="button" :disabled="loading || page.offset === 0" @click="previous">上一页</button>
      <button type="button" :disabled="loading || page.next_offset == null" @click="next">下一页</button>
    </template>
  </details>
</template>
