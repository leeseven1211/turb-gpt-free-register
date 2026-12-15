<script setup lang="ts">
import { nextTick, onScopeDispose, ref } from 'vue';
import { request as clientRequest } from '../../api/client';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import { useNativeDialog } from '../../shared/useNativeDialog';

const props = defineProps<{
  request?: (path: string, options?: RequestInit) => Promise<unknown>;
  onDone?: () => void | Promise<unknown>;
}>();

const dialog = ref<HTMLDialogElement>();
const logEl = ref<HTMLPreElement>();
const opened = ref(false);
const email = ref('');
const logText = ref('加载中…');
const fetchReq = useAbortableRequest();
let timer: ReturnType<typeof setInterval> | undefined;

useNativeDialog(
  dialog,
  () => opened.value,
  () => true,
);

function stopTimer(): void {
  if (timer !== undefined) {
    clearInterval(timer);
    timer = undefined;
  }
}

async function poll(): Promise<void> {
  const target = email.value;
  if (!opened.value || !target) return;
  const req = fetchReq.start();
  const send = props.request ?? clientRequest;
  try {
    const res = (await send(`/api/accounts/live-check-log?email=${encodeURIComponent(target)}`, {
      signal: req.signal,
    })) as { log?: string; running?: boolean };
    if (!req.isCurrent() || !opened.value) return;
    const pre = logEl.value;
    const atBottom = pre ? pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 30 : false;
    logText.value = res.log || '(暂无日志，等待任务写入…)';
    await nextTick();
    if (atBottom && logEl.value) logEl.value.scrollTop = logEl.value.scrollHeight;
    if (!res.running) {
      stopTimer();
      await props.onDone?.();
    }
  } catch {
    // 轮询失败时保持当前日志输出。
  }
}

function open(targetEmail: string): void {
  stopTimer();
  fetchReq.cancel();
  email.value = targetEmail;
  logText.value = '加载中…';
  opened.value = true;
  void poll();
  timer = setInterval(() => void poll(), 2000);
}

function close(): void {
  stopTimer();
  fetchReq.cancel();
  opened.value = false;
  email.value = '';
}

onScopeDispose(close);
defineExpose({ open, close });
</script>

<template>
  <dialog
    ref="dialog"
    class="ac-live-log-dialog"
    aria-modal="true"
    aria-labelledby="accountLiveLogTitle"
    @cancel.prevent="close"
    @close="close"
  >
    <header class="ac-live-log-dialog__header">
      <h3 id="accountLiveLogTitle" class="ac-live-log-dialog__title">
        查活实时日志：<span>{{ email }}</span>
      </h3>
      <button type="button" class="ui-button" @click="close">关闭</button>
    </header>
    <pre ref="logEl" class="log ac-live-log-dialog__body">{{ logText }}</pre>
  </dialog>
</template>

<style scoped>
dialog.ac-live-log-dialog {
  width: min(760px, calc(100vw - 24px));
  max-height: min(82vh, 720px);
  padding: 16px 18px;
  border: 1px solid var(--ui-border-strong, #cbd5e1);
  border-radius: var(--ui-radius-lg, 14px);
  background: var(--ui-surface, #fff);
  color: var(--ui-text, #0f172a);
}

.ac-live-log-dialog__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}

.ac-live-log-dialog__title {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
  overflow-wrap: anywhere;
}

.ac-live-log-dialog__body {
  margin: 0;
  max-height: min(64vh, 580px);
  overflow: auto;
}
</style>
