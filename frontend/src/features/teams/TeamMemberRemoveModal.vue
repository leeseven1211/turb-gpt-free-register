<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { useNativeDialog } from '../../shared/useNativeDialog';
import {
  teamMemberRemoveReason,
  type TeamDTO,
  type TeamDecimalId,
  type TeamMemberDTO,
  type TeamSyncActionResponse,
} from './contracts';
import { teamRoleLabel } from './statusLabels';

const props = defineProps<{
  api: TeamsApi;
  teamId: TeamDecimalId;
  managerAccountId?: TeamDecimalId;
  managerEmail?: string | null;
  managerRole?: TeamDTO['role'];
  members: readonly TeamMemberDTO[];
  open: boolean;
  visible: boolean;
}>();
const emit = defineEmits<{ close: []; accepted: [receipt: TeamSyncActionResponse] }>();
const dialogRef = ref<HTMLDialogElement>();
const active = computed(() => props.open && props.visible);
useNativeDialog(
  dialogRef,
  () => active.value,
  () => props.visible,
);
const submitting = ref(false);
const errorMessage = ref('');
const targets = computed(() =>
  props.members.map((member) => ({
    member,
    reason: teamMemberRemoveReason(member, props.managerAccountId, props.managerRole, props.managerEmail),
  })),
);
const eligibleCount = computed(() => targets.value.filter((target) => !target.reason).length);
const submitDisabled = computed(
  () => submitting.value || !props.members.length || eligibleCount.value !== props.members.length,
);
let session = 0;
let controller: AbortController | null = null;

function invalidate(): void {
  session += 1;
  controller?.abort();
  controller = null;
  submitting.value = false;
  errorMessage.value = '';
}
watch(
  [
    () => props.open,
    () => props.visible,
    () => props.teamId,
    () => props.members,
    () => props.managerAccountId,
    () => props.managerRole,
    () => props.managerEmail,
  ],
  invalidate,
  { flush: 'sync' },
);
onBeforeUnmount(invalidate);

function requestClose(): void {
  invalidate();
  emit('close');
}

async function submit(): Promise<void> {
  if (!active.value || submitDisabled.value) return;
  const teamId = props.teamId;
  const memberIds = props.members.map((member) => member.id);
  const currentSession = session;
  const requestController = new AbortController();
  controller = requestController;
  const current = () =>
    currentSession === session &&
    active.value &&
    props.teamId === teamId &&
    !requestController.signal.aborted;
  submitting.value = true;
  errorMessage.value = '';
  try {
    const receipt = await props.api.removeMembers(
      teamId,
      { member_ids: memberIds },
      requestController.signal,
    );
    if (!current()) return;
    emit('accepted', receipt);
    emit('close');
  } catch (error) {
    if (current()) errorMessage.value = error instanceof Error ? error.message : '移出请求提交失败，请重试';
  } finally {
    if (current()) submitting.value = false;
    if (controller === requestController) controller = null;
  }
}

function onBackdropClick(event: MouseEvent): void {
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
    aria-labelledby="teamMemberRemoveDialogTitle"
    :aria-busy="submitting"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <h3 id="teamMemberRemoveDialogTitle" class="tm-dialog__title">移出成员</h3>
        <p class="tm-dialog__desc">
          已选 {{ members.length }} 名成员，可移出 {{ eligibleCount }} 名，无法移出
          {{ members.length - eligibleCount }} 名。
        </p>
      </div>
      <button type="button" class="tm-dialog__close" aria-label="关闭移出成员弹窗" @click="requestClose">
        ×
      </button>
    </div>
    <form id="teamMemberRemoveForm" class="tm-dialog__body" novalidate @submit.prevent="submit">
      <div class="tm-banner tm-banner--warning">
        <div class="tm-banner__copy">
          确认后，管理母号会将所选成员移出此工作区，成员将失去该工作区的访问权限。
        </div>
      </div>
      <p class="tm-field__hint">
        由管理母号执行，无需成员登录凭据；已停用的账号和未关联本地账号的成员也可移出。
      </p>
      <div class="tm-cell-stack">
        <div v-for="target in targets" :key="target.member.id" class="tm-cell-stack">
          <span class="tm-cell-sub"
            >{{ target.member.email || target.member.remote_user_id || `成员 #${target.member.id}` }} ·
            {{ teamRoleLabel(target.member.role) }}</span
          >
          <span v-if="target.reason" class="tm-cell-sub">{{ target.reason }}</span>
        </div>
      </div>
      <p v-if="eligibleCount !== members.length" class="tm-field__hint">请返回列表调整所选成员后再提交。</p>
      <p class="tm-field__hint">提交后可在任务中心查看逐项结果和重跑，完成后自动刷新成员列表。</p>
      <div v-if="errorMessage" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ errorMessage }}</div>
      </div>
    </form>
    <div class="tm-dialog__foot">
      <span class="tm-field__hint">所选 {{ members.length }} 名成员</span>
      <div class="tm-dialog__foot-right">
        <button type="button" class="tm-btn" @click="requestClose">取消</button>
        <button
          type="submit"
          form="teamMemberRemoveForm"
          class="tm-btn tm-btn--danger"
          :disabled="submitDisabled"
        >
          {{ submitting ? '提交中…' : `确认移出 ${members.length} 名成员` }}
        </button>
      </div>
    </div>
  </dialog>
</template>
