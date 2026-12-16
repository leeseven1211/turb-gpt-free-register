<script setup lang="ts">
import { ref } from 'vue';
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
} from 'reka-ui';
import { badgeTone, type ProjectedBulkTarget } from './bulkDetailPresentation';

const props = defineProps<{
  open: boolean;
  row: ProjectedBulkTarget | null;
  trigger: HTMLElement | null;
  openTask?: (taskId: string, runId?: string | null) => unknown;
}>();

const emit = defineEmits<{
  'update:open': [boolean];
  close: [];
  clearTrigger: [];
}>();

const copiedKey = ref('');

async function copyText(key: string, text: string) {
  try {
    await navigator.clipboard?.writeText(text);
    copiedKey.value = key;
    setTimeout(() => {
      if (copiedKey.value === key) copiedKey.value = '';
    }, 1600);
  } catch {
    /* Clipboard is optional in test or restricted environments. */
  }
}

function diagnosticText(row: ProjectedBulkTarget) {
  return [
    `账号：${row.account} (#${row.accountId})`,
    `状态：${row.state}${row.stage ? ` · ${row.stage}` : ''}`,
    row.errorCode ? `错误码：${row.errorCode}` : '',
    row.errorMessage ? `错误原因：${row.errorMessage}` : '',
    `结果摘要：${row.summary}`,
    row.taskId ? `所属执行：任务 #${row.taskId}${row.runId ? ` · 运行 #${row.runId}` : ''}` : '',
  ]
    .filter(Boolean)
    .join('\n');
}

function inspectExecution(taskId: string, runId: string | null = null) {
  emit('close');
  void props.openTask?.(taskId, runId);
}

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
  <DialogRoot :open="open" @update:open="emit('update:open', $event)">
    <DialogPortal>
      <DialogOverlay class="bulk-vue-overlay" />
      <DialogContent
        class="bulk-vue-dialog bulk-target-dialog"
        @escape-key-down="
          (event) => {
            event.preventDefault();
            emit('close');
          }
        "
        @close-auto-focus="restore"
      >
        <div class="bulk-td-header">
          <DialogTitle>账号执行详情</DialogTitle>
          <div v-if="row" class="bulk-td-identity">
            <DialogDescription>{{ row.account }} · 账号 #{{ row.accountId }}</DialogDescription>
            <button type="button" class="bulk-link" @click="copyText('account', row.account)">
              {{ copiedKey === 'account' ? '已复制邮箱' : '复制邮箱' }}
            </button>
          </div>
          <div v-if="row" class="bulk-td-badges">
            <span class="ui-badge" :class="`ui-badge--${badgeTone(row.stateKey)}`">{{ row.state }}</span>
            <span v-if="row.stage" class="bulk-pill">阶段：{{ row.stage }}</span>
          </div>
        </div>
        <div v-if="row && (row.errorMessage || row.reason || row.errorCode)" class="bulk-diag-callout">
          <div class="bulk-diag-head">
            <div class="bulk-diag-title">
              <span>{{ row.reasonShort || '执行异常' }}</span>
              <code v-if="row.errorCode" class="bulk-error-code">{{ row.errorCode }}</code>
            </div>
            <button
              type="button"
              class="bulk-link"
              @click="
                copyText('error', [row.errorCode, row.errorMessage || row.reason].filter(Boolean).join('\n'))
              "
            >
              {{ copiedKey === 'error' ? '已复制报错' : '复制报错' }}
            </button>
          </div>
          <p class="bulk-diag-message">{{ row.errorMessage || row.reason || row.errorCode }}</p>
        </div>
        <div v-if="row" class="bulk-td-section">
          <span class="bulk-td-label">结果摘要</span>
          <p class="bulk-td-summary">{{ row.summary }}</p>
        </div>
        <div v-if="row?.capabilityItems.length" class="bulk-td-section">
          <span class="bulk-td-label">能力结果</span>
          <div class="bulk-cap-grid">
            <div v-for="cap in row.capabilityItems" :key="cap.key" class="bulk-cap-item">
              <span>
                {{ cap.label }}<span class="bulk-sr-only">：{{ cap.stateLabel }}</span>
              </span>
              <span class="ui-badge" :class="`ui-badge--${cap.tone}`">{{ cap.stateLabel }}</span>
            </div>
          </div>
        </div>
        <div v-if="row" class="bulk-td-section">
          <dl class="bulk-td-meta">
            <div>
              <dt>所属执行</dt>
              <dd>
                {{ row.taskId ? '任务 #' + row.taskId : '尚未创建执行'
                }}{{ row.runId ? ' · 运行 #' + row.runId : '' }}
              </dd>
            </div>
            <div v-if="row.blockerTaskId">
              <dt>占用任务（其他执行）</dt>
              <dd>#{{ row.blockerTaskId }}</dd>
            </div>
          </dl>
        </div>
        <div class="bulk-vue-dialog-actions">
          <button
            v-if="row?.taskId && openTask"
            type="button"
            class="ui-button ui-button--primary"
            data-target-open-task
            @click="inspectExecution(row.taskId, row.runId)"
          >
            查看执行与日志
          </button>
          <button
            v-if="row?.blockerTaskId && openTask"
            type="button"
            class="ui-button"
            data-target-open-blocker
            @click="inspectExecution(row.blockerTaskId, null)"
          >
            查看占用任务
          </button>
          <button v-if="row" type="button" class="ui-button" @click="copyText('all', diagnosticText(row))">
            {{ copiedKey === 'all' ? '已复制诊断' : '复制诊断' }}
          </button>
          <DialogClose class="ui-button" data-close-detail>关闭</DialogClose>
        </div>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>
