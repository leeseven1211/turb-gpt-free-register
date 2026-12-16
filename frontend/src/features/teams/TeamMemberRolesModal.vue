<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { useNativeDialog } from '../../shared/useNativeDialog';
import {
  canChangeTeamMemberRole,
  teamMemberLeaveReason,
  type TeamDecimalId,
  type TeamMemberDTO,
  type TeamMemberTargetRole,
  type TeamSyncActionResponse,
} from './contracts';
import { teamRoleLabel } from './statusLabels';

const props = defineProps<{
  api: TeamsApi;
  teamId: TeamDecimalId;
  managerAccountId?: TeamDecimalId;
  members: readonly TeamMemberDTO[];
  open: boolean;
  visible: boolean;
  action?: 'roles' | 'leave';
}>();
const emit = defineEmits<{
  close: [];
  accepted: [receipt: TeamSyncActionResponse];
}>();

const dialogRef = ref<HTMLDialogElement>();
const active = computed(() => props.open && props.visible);
const leaving = computed(() => props.action === 'leave');
const formId = computed(() => (leaving.value ? 'teamMemberLeaveForm' : 'teamMemberRolesForm'));
useNativeDialog(
  dialogRef,
  () => active.value,
  () => props.visible,
);
const targetRole = ref<TeamMemberTargetRole>('member');
const submitting = ref(false);
const errorMessage = ref('');
const roles: TeamMemberTargetRole[] = ['owner', 'admin', 'member'];
const includesManager = computed(
  () =>
    Boolean(props.managerAccountId) &&
    props.members.some((member) => member.account?.id === props.managerAccountId),
);
const targetsValid = computed(() => props.members.length > 0 && props.members.every(canChangeTeamMemberRole));
const selectedRoleBlocked = computed(() => includesManager.value && targetRole.value !== 'owner');
const leaveTargets = computed(() =>
  props.members.map((member) => ({
    member,
    reason: teamMemberLeaveReason(member, props.managerAccountId),
  })),
);
const leaveEligibleCount = computed(() => leaveTargets.value.filter((target) => !target.reason).length);
const submitDisabled = computed(
  () =>
    submitting.value ||
    !props.members.length ||
    (leaving.value
      ? leaveEligibleCount.value !== props.members.length
      : !targetsValid.value || selectedRoleBlocked.value),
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
  [() => props.open, () => props.teamId, () => props.visible, () => props.members, () => props.action],
  () => {
    invalidate();
    const currentRole = props.members[0]?.role;
    targetRole.value = includesManager.value
      ? 'owner'
      : roles.includes(currentRole as TeamMemberTargetRole)
        ? (currentRole as TeamMemberTargetRole)
        : 'member';
  },
  { flush: 'sync', immediate: true },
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
  const role = targetRole.value;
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
    const receipt = leaving.value
      ? await props.api.leaveMembers(teamId, { member_ids: memberIds }, requestController.signal)
      : await props.api.changeMemberRoles(teamId, { member_ids: memberIds, role }, requestController.signal);
    if (!current()) return;
    emit('accepted', receipt);
    emit('close');
  } catch (error) {
    if (!current()) return;
    errorMessage.value =
      error instanceof Error
        ? error.message
        : leaving.value
          ? '退出请求提交失败，请重试'
          : '角色调整请求提交失败，请重试';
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
    aria-labelledby="teamMemberRolesDialogTitle"
    :aria-busy="submitting"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <h3 id="teamMemberRolesDialogTitle" class="tm-dialog__title">
          {{ leaving ? '退出工作区' : '调整成员角色' }}
        </h3>
        <p v-if="leaving" class="tm-dialog__desc">
          已选 {{ members.length }} 名成员，可退出 {{ leaveEligibleCount }} 名，无法退出
          {{ members.length - leaveEligibleCount }} 名。
        </p>
        <p v-else class="tm-dialog__desc">将调整所选 {{ members.length }} 名成员的工作区角色。</p>
      </div>
      <button
        type="button"
        class="tm-dialog__close"
        :aria-label="leaving ? '关闭退出工作区弹窗' : '关闭角色调整弹窗'"
        @click="requestClose"
      >
        ×
      </button>
    </div>
    <form :id="formId" class="tm-dialog__body" novalidate @submit.prevent="submit">
      <div v-if="leaving" class="tm-banner tm-banner--warning">
        <div class="tm-banner__copy">确认后，所选账号将退出此工作区，并失去该工作区的访问权限。</div>
      </div>
      <div class="tm-cell-stack">
        <div v-for="target in leaveTargets" :key="target.member.id" class="tm-cell-stack">
          <span class="tm-cell-sub">
            {{ target.member.email || target.member.remote_user_id || `成员 #${target.member.id}` }} ·
            {{ teamRoleLabel(target.member.role) }}
          </span>
          <span v-if="leaving && target.reason" class="tm-cell-sub">{{ target.reason }}</span>
        </div>
      </div>
      <label v-if="!leaving" class="tm-field">
        <span class="tm-field__label">目标角色</span>
        <select
          v-model="targetRole"
          name="member-role-target"
          :disabled="submitting"
          :aria-describedby="includesManager ? 'teamMemberRolesManagerHint' : undefined"
        >
          <option
            v-for="role in roles"
            :key="role"
            :value="role"
            :disabled="includesManager && role !== 'owner'"
          >
            {{ teamRoleLabel(role) }}
          </option>
        </select>
      </label>
      <p v-if="!leaving && includesManager" id="teamMemberRolesManagerHint" class="tm-field__hint">
        所选成员包含现任管理母号，降级前请先更换管理母号。
      </p>
      <p v-if="leaving && leaveEligibleCount !== members.length" class="tm-field__hint">
        请返回列表调整所选成员后再提交。
      </p>
      <p class="tm-field__hint">提交后可在任务中心查看逐项结果和重试，完成后自动刷新成员列表。</p>
      <div v-if="errorMessage" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ errorMessage }}</div>
      </div>
    </form>
    <div class="tm-dialog__foot">
      <span v-if="leaving" class="tm-field__hint">所选 {{ members.length }} 名成员</span>
      <span v-else class="tm-field__hint">{{ members.length }} 名成员 → {{ teamRoleLabel(targetRole) }}</span>
      <div class="tm-dialog__foot-right">
        <button type="button" class="tm-btn" @click="requestClose">取消</button>
        <button
          type="submit"
          :form="formId"
          class="tm-btn tm-btn--primary"
          :class="{ 'tm-btn--danger': leaving }"
          :disabled="submitDisabled"
        >
          {{
            submitting
              ? '提交中…'
              : leaving
                ? `确认让 ${members.length} 名成员退出`
                : `确认将 ${members.length} 名成员设为${teamRoleLabel(targetRole)}`
          }}
        </button>
      </div>
    </div>
  </dialog>
</template>
