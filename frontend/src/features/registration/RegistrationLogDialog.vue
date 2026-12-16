<script setup lang="ts">
import { ref } from 'vue';
import type { RegistrationId } from '../../api/registration';
import { useNativeDialog } from '../../shared/useNativeDialog';
import DiagnosticPanel from '../tasks/detail/DiagnosticPanel.vue';
import type { RegistrationOwnerState } from './registrationState';
import type { StatusTone } from './registrationPagePresentation';

const props = defineProps<{
  detail: RegistrationOwnerState['detail'];
  active: boolean;
  statusLabel: (value: unknown) => string;
  statusTone: (job: unknown) => StatusTone;
}>();

const emit = defineEmits<{
  close: [];
  compare: [];
  releaseDebug: [];
  child: [RegistrationId, RegistrationId | null];
}>();

const logDialog = ref<HTMLDialogElement>();
useNativeDialog(
  logDialog,
  () => props.detail.id !== null,
  () => props.active,
);

function logBackdrop(event: MouseEvent) {
  const dialog = logDialog.value;
  if (!dialog || event.target !== dialog) return;
  const box = dialog.getBoundingClientRect();
  if (
    event.clientX < box.left ||
    event.clientX > box.right ||
    event.clientY < box.top ||
    event.clientY > box.bottom
  )
    emit('close');
}
</script>

<template>
  <dialog
    ref="logDialog"
    class="registration-dialog registration-log-dialog"
    aria-labelledby="registration-log-title"
    @cancel.prevent="emit('close')"
    @close="emit('close')"
    @click="logBackdrop"
  >
    <header>
      <div class="registration-dialog-title">
        <h2 id="registration-log-title">任务 #{{ detail.id }} 日志</h2>
        <template v-if="detail.job">
          <span v-if="detail.job.email" class="registration-dialog-email" :title="String(detail.job.email)">{{
            detail.job.email
          }}</span>
          <span class="ui-badge registration-status-badge" :class="`ui-badge--${statusTone(detail.job)}`">{{
            statusLabel(
              detail.job.debug_state === 'paused'
                ? 'debug_paused'
                : detail.job.display_status || detail.job.status,
            )
          }}</span>
        </template>
      </div>
      <button type="button" class="ui-button registration-dialog-close" @click="emit('close')">关闭</button>
    </header>
    <div class="registration-dialog-body">
      <p v-if="detail.loading" class="registration-dialog-status">加载中…</p>
      <p v-if="detail.error" class="registration-dialog-error" role="alert">
        {{ detail.error }}
      </p>
      <DiagnosticPanel
        v-if="
          detail.job && (detail.job.diagnostic_state === 'ready' || detail.job.diagnostic_state === 'stale')
        "
        :diagnostic="detail.job.diagnostic"
        :state="detail.job.diagnostic_state"
        :revision="detail.job.diagnostic_revision"
        :raw="detail.job.error_message"
        @child="(taskId, runId) => emit('child', taskId, runId)"
      />
      <pre class="registration-dialog-log">{{ detail.log || '（暂无日志）' }}</pre>
      <div v-if="detail.debug?.enabled" class="registration-dialog-section">
        <strong>网络调试</strong>
        <div class="registration-dialog-actions">
          <button type="button" class="ui-button" :disabled="detail.comparing" @click="emit('compare')">
            与同批成功任务对比
          </button>
          <a class="ui-link" :href="`/api/jobs/${detail.id}/debug/har`" download>下载脱敏 HAR</a>
          <button type="button" class="ui-button ui-button--primary" @click="emit('releaseDebug')">
            结束调试并收口
          </button>
        </div>
        <pre v-if="detail.comparison">{{
          typeof detail.comparison === 'object'
            ? JSON.stringify(detail.comparison, null, 2)
            : detail.comparison
        }}</pre>
        <p v-if="detail.compareError" class="registration-dialog-error" role="alert">
          {{ detail.compareError }}
        </p>
      </div>
      <div v-if="detail.diagnostics?.captured" class="registration-dialog-section">
        <strong>失败诊断</strong>
        <a
          v-if="detail.diagnostics.screenshot_url"
          class="ui-link"
          :href="String(detail.diagnostics.screenshot_url)"
          target="_blank"
          rel="noopener"
          >打开失败截图</a
        >
        <details class="registration-dialog-details">
          <summary>完整诊断证据</summary>
          <pre>{{
            typeof detail.diagnostics === 'object'
              ? JSON.stringify(detail.diagnostics, null, 2)
              : detail.diagnostics
          }}</pre>
        </details>
      </div>
    </div>
  </dialog>
</template>
