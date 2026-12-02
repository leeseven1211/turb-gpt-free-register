<script setup lang="ts">
import {onBeforeUnmount, ref, watch} from 'vue';
import {tasksApi, type DiagnosticDetailRef, type DiagnosticItemPage, type TaskId} from '../../../api/tasks';
import {optionalTaskId} from '../../../api/taskIds';
import {label} from '../presentation';
import {reasonLabel} from '../diagnostic';

const props = defineProps<{detailRef: DiagnosticDetailRef}>();
const emit = defineEmits<{child: [TaskId, TaskId | null]}>();
const opened = ref(false), loading = ref(false), error = ref('');
const page = ref<DiagnosticItemPage | null>(null);
let controller: AbortController | null = null;
let generation = 0;
async function load(offset = 0) {
  controller?.abort(); controller = new AbortController();
  const version = ++generation;
  loading.value = true; error.value = '';
  try { const result = await tasksApi.diagnosticItems(props.detailRef, offset, 25, controller.signal); if (version === generation) page.value = result; }
  catch (cause) { if (version === generation && !controller.signal.aborted) error.value = cause instanceof Error ? cause.message : '明细读取失败'; }
  finally { if (version === generation) loading.value = false; }
}
function child(item: Record<string, unknown>) { const id = optionalTaskId(item.task_id); if (id) emit('child', id, optionalTaskId(item.run_id)); }
function toggle(event: Event) { opened.value = (event.target as HTMLDetailsElement).open; if (opened.value && !page.value && !loading.value) void load(); }
watch(() => props.detailRef, () => { controller?.abort(); ++generation; page.value = null; if (opened.value) void load(); });
onBeforeUnmount(() => { ++generation; controller?.abort(); });
</script>
<template>
  <details @toggle="toggle"><summary>查看完整逐项结果</summary>
    <p v-if="error" role="alert">{{ error }} <button type="button" @click="load(page?.offset || 0)">重试</button></p>
    <p v-if="loading" role="status">正在读取逐项结果…</p>
    <template v-if="page">
      <p>共 {{ page.total }} 项，当前 {{ page.total ? page.offset + 1 : 0 }}–{{ page.offset + page.items.length }}</p>
      <ul><li v-for="(item, index) in page.items" :key="index">
        <button v-if="item.task_id" type="button" class="ui-link" @click="child(item)">任务 #{{ item.task_id }}<template v-if="item.run_id"> · 运行 #{{ item.run_id }}</template></button>
        <span v-else>项目 {{ item.key || item.member_id || page.offset + index + 1 }}</span>
        · {{ label('status', item.status || item.execution_status) }}
        <template v-if="item.reason_code || item.error_code"> · {{ reasonLabel(String(item.reason_code || item.error_code)) }}</template>
        <details><summary>原始明细</summary><pre>{{ JSON.stringify(item, null, 2) }}</pre></details>
      </li></ul>
      <button type="button" :disabled="loading || page.offset === 0" @click="load(Math.max(0, page.offset - 25))">上一页</button>
      <button type="button" :disabled="loading || page.next_offset == null" @click="load(page.next_offset || 0)">下一页</button>
    </template>
  </details>
</template>
