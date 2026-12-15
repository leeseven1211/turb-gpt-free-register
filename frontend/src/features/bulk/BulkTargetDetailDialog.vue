<script setup lang="ts">
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui';
import type { ProjectedBulkTarget } from './bulkDetailPresentation';

const props = defineProps<{
  open: boolean;
  row: ProjectedBulkTarget | null;
  trigger: HTMLElement | null;
}>();

const emit = defineEmits<{
  'update:open': [boolean];
  close: [];
  clearTrigger: [];
}>();

function restore(event: Event) {
  event.preventDefault();
  const target = props.trigger;
  emit('clearTrigger');
  if (!target?.isConnected || target.hasAttribute('disabled') || target.closest('[hidden],[inert]')) return;
  let node: HTMLElement | null = target;
  while (node) {
    if (getComputedStyle(node).display === 'none' || getComputedStyle(node).visibility === 'hidden') return;
    node = node.parentElement;
  }
  target.focus({ preventScroll: true });
}
</script>
<template>
  <DialogRoot :open="open" @update:open="emit('update:open', $event)"
    ><DialogPortal
      ><DialogOverlay class="bulk-vue-overlay" /><DialogContent
        class="bulk-vue-dialog"
        @escape-key-down="
          (event) => {
            event.preventDefault();
            emit('close');
          }
        "
        @close-auto-focus="restore"
        ><DialogTitle>账号执行详情</DialogTitle
        ><DialogDescription>{{ row?.account }} · 账号 #{{ row?.accountId }}</DialogDescription>
        <dl v-if="row" class="bulk-vue-result-details">
          <dt>结果 / 阶段</dt>
          <dd>{{ row.state }} · {{ row.stage || '—' }}</dd>
          <dt>结果摘要</dt>
          <dd>{{ row.summary }}</dd>
          <template v-if="row.capabilities"
            ><dt>能力结果</dt>
            <dd>{{ row.capabilities }}</dd></template
          >
          <dt>错误分类 / 错误码</dt>
          <dd>{{ row.reasonContent || '—' }}</dd>
          <dt>所属执行</dt>
          <dd>
            {{ row.taskId ? '任务 #' + row.taskId : '尚未创建执行'
            }}{{ row.runId ? ' · 运行 #' + row.runId : '' }}
          </dd>
          <template v-if="row.blockerTaskId"
            ><dt>占用任务（其他执行）</dt>
            <dd>#{{ row.blockerTaskId }}</dd></template
          >
        </dl>
        <DialogClose class="jobs-tb-btn" data-close-detail>关闭</DialogClose></DialogContent
      ></DialogPortal
    ></DialogRoot
  >
</template>
