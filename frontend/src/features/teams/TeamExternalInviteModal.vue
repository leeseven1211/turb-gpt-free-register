<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import { useNativeDialog } from '../../shared/useNativeDialog';
import type { JoinRequestDTO, TeamDTO, TeamDecimalId } from './contracts';
import { teamDisplayName } from './statusLabels';

const props = defineProps<{
  open: boolean;
  api: TeamsApi;
  team: TeamDTO | null;
  visible: boolean;
}>();
const emit = defineEmits<{
  close: [];
  submitted: [receipt: JoinRequestDTO, teamId: TeamDecimalId];
  notify: [message: string];
}>();

const dialogRef = ref<HTMLDialogElement>();
const active = computed(() => props.open && props.visible);
useNativeDialog(
  dialogRef,
  () => active.value,
  () => props.visible,
);

const email = ref('');
const submitting = ref(false);
const errorMessage = ref('');
const emailError = ref(false);
let session = 0;
let controller: AbortController | null = null;

function invalidate() {
  ++session;
  controller?.abort();
  controller = null;
  submitting.value = false;
  errorMessage.value = '';
  emailError.value = false;
}

watch(
  [() => props.open, () => props.team?.id, () => props.visible],
  ([open, teamId], previous) => {
    invalidate();
    if (open && (previous?.[0] !== open || previous?.[1] !== teamId)) email.value = '';
  },
  { flush: 'sync' },
);
onBeforeUnmount(invalidate);

async function submit() {
  const team = props.team;
  if (!active.value || !team || submitting.value) return;
  const normalizedEmail = email.value.trim();
  errorMessage.value = '';
  emailError.value = false;
  if (normalizedEmail.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail)) {
    errorMessage.value = '请输入有效的邮箱地址';
    emailError.value = true;
    return;
  }

  const currentSession = session;
  const requestController = new AbortController();
  controller = requestController;
  const current = () =>
    currentSession === session &&
    active.value &&
    props.team?.id === team.id &&
    !requestController.signal.aborted;
  submitting.value = true;
  try {
    const receipt = await props.api.inviteExternal(
      team.id,
      { email: normalizedEmail },
      requestController.signal,
    );
    if (!current()) return;
    const { occupied_count, effective_limit, additional_required } = receipt.capacity;
    let notice = '外部邀请请求已受理，可在邀请列表查看发送进度';
    if (occupied_count === null || effective_limit === null || additional_required === null) {
      notice = '外部邀请请求已受理，等待同步核对工作区人数与可用名额';
    } else if (additional_required > 0 && occupied_count + additional_required > effective_limit) {
      notice = `外部邀请请求已受理，当前占用 ${occupied_count} 人，上限 ${effective_limit} 人，名额不足，等待可用名额`;
    }
    emit('notify', notice);
    emit('submitted', receipt, team.id);
    emit('close');
  } catch (error) {
    if (!current()) return;
    errorMessage.value = error instanceof Error ? error.message : '外部邀请请求提交失败，请重试';
    emailError.value = error instanceof TeamApiError && error.field === 'email';
  } finally {
    if (current()) submitting.value = false;
    if (controller === requestController) controller = null;
  }
}

function requestClose() {
  invalidate();
  emit('close');
}

function onBackdropClick(event: MouseEvent) {
  const dialog = dialogRef.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (
    (rect.width === 0 && rect.height === 0) ||
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  )
    requestClose();
}
</script>

<template>
  <dialog
    ref="dialogRef"
    class="tm-dialog"
    aria-labelledby="teamExternalInviteDialogTitle"
    :aria-busy="submitting"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <p class="tm-dialog__kicker">TEAM INVITATION</p>
        <h3 id="teamExternalInviteDialogTitle" class="tm-dialog__title">邀请外部账号</h3>
        <p class="tm-dialog__desc">
          <template v-if="team">邀请加入「{{ teamDisplayName(team) }}」</template>
        </p>
      </div>
      <button type="button" class="tm-dialog__close" aria-label="关闭外部邀请弹窗" @click="requestClose">
        ×
      </button>
    </div>
    <form id="teamExternalInviteForm" class="tm-dialog__body" novalidate @submit.prevent="submit">
      <div class="tm-banner tm-banner--info">
        <div class="tm-banner__copy">此邮箱将标记为外部账号，非本系统管理。邀请由对方自行接受。</div>
      </div>
      <label class="tm-field">
        <span class="tm-field__label">朋友的邮箱</span>
        <input
          v-model="email"
          type="email"
          name="external-invite-email"
          autocomplete="email"
          maxlength="254"
          placeholder="friend@example.com"
          :disabled="submitting"
          :aria-invalid="emailError ? 'true' : undefined"
          :aria-describedby="errorMessage ? 'teamExternalInviteError' : 'teamExternalInviteHint'"
        />
        <span id="teamExternalInviteHint" class="tm-field__hint"
          >对方无需先录入本系统；发送后可在邀请列表查看进度。</span
        >
      </label>
      <div v-if="errorMessage" id="teamExternalInviteError" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ errorMessage }}</div>
      </div>
    </form>
    <div class="tm-dialog__foot">
      <span class="tm-field__hint">使用工作区现有席位</span>
      <div class="tm-dialog__foot-right">
        <button type="button" class="tm-btn" @click="requestClose">取消</button>
        <button
          type="submit"
          form="teamExternalInviteForm"
          class="tm-btn tm-btn--primary"
          :disabled="submitting || !team"
        >
          {{ submitting ? '提交中…' : '发送邀请' }}
        </button>
      </div>
    </div>
  </dialog>
</template>
