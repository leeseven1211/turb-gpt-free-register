<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { useNativeDialog } from '../../shared/useNativeDialog';
import { canChangeTeamMemberRole, type TeamDecimalId, type TeamMemberDTO, type TeamMemberTargetRole, type TeamSyncActionResponse } from './contracts';
import { teamRoleLabel } from './statusLabels';

const props = defineProps<{
  api: TeamsApi;
  teamId: TeamDecimalId;
  managerAccountId?: TeamDecimalId;
  members: readonly TeamMemberDTO[];
  open: boolean;
  visible: boolean;
}>();
const emit = defineEmits<{
  close: [];
  accepted: [receipt: TeamSyncActionResponse];
}>();

const dialogRef = ref<HTMLDialogElement>();
const active = computed(() => props.open && props.visible);
useNativeDialog(dialogRef, () => active.value, () => props.visible);
const targetRole = ref<TeamMemberTargetRole>('member');
const submitting = ref(false);
const errorMessage = ref('');
const roles: TeamMemberTargetRole[] = ['owner', 'admin', 'member'];
const includesManager = computed(() => Boolean(props.managerAccountId) &&
  props.members.some(member => member.account?.id === props.managerAccountId));
const targetsValid = computed(() => props.members.length > 0 && props.members.every(canChangeTeamMemberRole));
const selectedRoleBlocked = computed(() => includesManager.value && targetRole.value !== 'owner');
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
  [() => props.open, () => props.teamId, () => props.visible, () => props.members],
  () => {
    invalidate();
    const currentRole = props.members[0]?.role;
    targetRole.value = includesManager.value ? 'owner' :
      roles.includes(currentRole as TeamMemberTargetRole) ? currentRole as TeamMemberTargetRole : 'member';
  },
  { flush: 'sync', immediate: true },
);
onBeforeUnmount(invalidate);

function requestClose(): void {
  invalidate();
  emit('close');
}

async function submit(): Promise<void> {
  if (!active.value || submitting.value || !targetsValid.value || selectedRoleBlocked.value) return;
  const teamId = props.teamId;
  const memberIds = props.members.map(member => member.id);
  const role = targetRole.value;
  const currentSession = session;
  const requestController = new AbortController();
  controller = requestController;
  const current = () => currentSession === session && active.value && props.teamId === teamId &&
    !requestController.signal.aborted;
  submitting.value = true;
  errorMessage.value = '';
  try {
    const receipt = await props.api.changeMemberRoles(teamId, { member_ids: memberIds, role }, requestController.signal);
    if (!current()) return;
    emit('accepted', receipt);
    emit('close');
  } catch (error) {
    if (!current()) return;
    errorMessage.value = error instanceof Error ? error.message : '角色调整请求提交失败，请重试';
  } finally {
    if (current()) submitting.value = false;
    if (controller === requestController) controller = null;
  }
}

function onBackdropClick(event: MouseEvent): void {
  const dialog = dialogRef.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if ((rect.width === 0 && rect.height === 0) || event.clientX < rect.left || event.clientX > rect.right ||
    event.clientY < rect.top || event.clientY > rect.bottom) requestClose();
}
</script>

<template>
  <dialog
    ref="dialogRef"
    class="tm-dialog"
    aria-labelledby="teamMemberRolesDialogTitle"
    :aria-busy="submitting"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <h3 id="teamMemberRolesDialogTitle" class="tm-dialog__title">调整成员角色</h3>
        <p class="tm-dialog__desc">将调整所选 {{ members.length }} 名成员的工作区角色。</p>
      </div>
      <button type="button" class="tm-dialog__close" aria-label="关闭角色调整弹窗" @click="requestClose">×</button>
    </div>
    <form id="teamMemberRolesForm" class="tm-dialog__body" novalidate @submit.prevent="submit">
      <div class="tm-cell-stack">
        <span v-for="member in members" :key="member.id" class="tm-cell-sub">
          {{ member.email || member.remote_user_id || `成员 #${member.id}` }} · {{ teamRoleLabel(member.role) }}
        </span>
      </div>
      <label class="tm-field">
        <span class="tm-field__label">目标角色</span>
        <select
          v-model="targetRole"
          name="member-role-target"
          :disabled="submitting"
          :aria-describedby="includesManager ? 'teamMemberRolesManagerHint' : undefined"
        >
          <option v-for="role in roles" :key="role" :value="role" :disabled="includesManager && role !== 'owner'">
            {{ teamRoleLabel(role) }}
          </option>
        </select>
      </label>
      <p v-if="includesManager" id="teamMemberRolesManagerHint" class="tm-field__hint">
        所选成员包含现任管理母号，降级前请先更换管理母号。
      </p>
      <p class="tm-field__hint">提交后在任务中心查看每名成员的处理结果，完成后自动刷新成员列表。</p>
      <div v-if="errorMessage" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ errorMessage }}</div>
      </div>
    </form>
    <div class="tm-dialog__foot">
      <span class="tm-field__hint">{{ members.length }} 名成员 → {{ teamRoleLabel(targetRole) }}</span>
      <div class="tm-dialog__foot-right">
        <button type="button" class="tm-btn" @click="requestClose">取消</button>
        <button
          type="submit"
          form="teamMemberRolesForm"
          class="tm-btn tm-btn--primary"
          :disabled="submitting || !targetsValid || selectedRoleBlocked"
        >
          {{ submitting ? '提交中…' : `确认将 ${members.length} 名成员设为${teamRoleLabel(targetRole)}` }}
        </button>
      </div>
    </div>
  </dialog>
</template>
