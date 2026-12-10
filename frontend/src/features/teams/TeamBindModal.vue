<script setup lang="ts">
import { ref } from 'vue';
import type { TeamDTO } from './contracts';
import { useNativeDialog } from '../../shared/useNativeDialog';
import { useTeamBinding } from './useTeamBinding';
import { PROBE_STAGE_STEPS, formatWorkspaceSeats, type TeamBindingProps } from './teamBindingState';
import { teamRoleLabel, teamRoleTone } from './statusLabels';
import TeamBindingAccountsPanel from './TeamBindingAccountsPanel.vue';
import TeamBindingProbePanel from './TeamBindingProbePanel.vue';
import TeamBindingWorkspacePicker from './TeamBindingWorkspacePicker.vue';
import TeamBindingOptions from './TeamBindingOptions.vue';

const props = defineProps<TeamBindingProps>();
const emit = defineEmits<{
  close: [];
  bound: [team: TeamDTO];
  managerUpdated: [team: TeamDTO];
  openExistingTeam: [teamId: string];
  notify: [message: string];
}>();

const dialogRef = ref<HTMLDialogElement>();
useNativeDialog(dialogRef, () => props.open && props.visible, () => props.visible);
const {
  searchQuery, accountsLoading, accountsError, accounts, selectedAccountId,
  localManagerTeamsByAccountId, managerAssociationsLoading, managerAssociationsError,
  probe, probeLoading, probeError, selectedWorkspaceId, displayNameInput, plannedLimitInput,
  formError, submitting, conflictExistingTeamId, isChangeManager, selectedAccount,
  isProbeRunning, isProbeExpired, selectedWorkspace, canSubmit, isCurrentManager,
  isWorkspaceSelectable, workspaceDisabledReason, stepClass, fetchAccounts, scheduleSearch,
  clearSearch, fetchManagerAssociations, selectAccount, startProbe, selectWorkspace, submit, requestClose,
} = useTeamBinding(props, emit);

function onBackdropClick(event: MouseEvent) {
  const dialog = dialogRef.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (rect.width === 0 && rect.height === 0) {
    requestClose();
    return;
  }
  if (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  ) {
    requestClose();
  }
}
</script>

<template>
  <dialog
    ref="dialogRef"
    class="tm-dialog tm-dialog--lg"
    aria-labelledby="teamBindDialogTitle"
    :aria-busy="submitting || isProbeRunning"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <p class="tm-dialog__kicker">
          {{ isChangeManager ? 'TEAM MANAGER HANDOVER' : 'TEAM WORKSPACE BINDING' }}
        </p>
        <h3 id="teamBindDialogTitle" class="tm-dialog__title">
          {{ isChangeManager ? '更换管理母号' : '绑定已有 Team 工作区' }}
        </h3>
        <p class="tm-dialog__desc">
          <template v-if="isChangeManager && team">
            目标工作区：<strong>{{ team.display_name || team.name || team.workspace_id }}</strong>
            （<span class="tm-mono">{{ team.workspace_id }}</span>），仅切换执行管理的本地母号，不转移远端所有权。
          </template>
          <template v-else>
            选择具备工作区管理权限的本地账号作为母号，通过后台探测核验工作区后建立本地关联。
          </template>
        </p>
      </div>
      <button
        type="button"
        class="tm-dialog__close"
        aria-label="关闭弹窗"
        :disabled="submitting"
        @click="requestClose"
      >
        ×
      </button>
    </div>

    <div class="tm-dialog__body">
      <TeamBindingAccountsPanel
        v-model:search-query="searchQuery"
        :submitting="submitting"
        :accounts-error="accountsError"
        :manager-associations-loading="managerAssociationsLoading"
        :manager-associations-error="managerAssociationsError"
        :accounts-loading="accountsLoading"
        :accounts="accounts"
        :selected-account-id="selectedAccountId"
        :local-manager-teams-by-account-id="localManagerTeamsByAccountId"
        :is-probe-running="isProbeRunning"
        :selected-account="selectedAccount"
        :is-current-manager="isCurrentManager"
        :team-role-label="teamRoleLabel"
        @schedule-search="scheduleSearch"
        @fetch-accounts="fetchAccounts"
        @clear-search="clearSearch"
        @fetch-manager-associations="fetchManagerAssociations"
        @select-account="selectAccount"
        @start-probe="startProbe"
      />

      <TeamBindingProbePanel
        :probe="probe"
        :probe-loading="probeLoading"
        :probe-error="probeError"
        :probe-stage-steps="PROBE_STAGE_STEPS"
        :step-class="stepClass"
        :selected-account-id="selectedAccountId"
        :is-probe-running="isProbeRunning"
        :submitting="submitting"
        :is-probe-expired="isProbeExpired"
        @start-probe="startProbe()"
      />

      <TeamBindingWorkspacePicker
        :probe="probe"
        :selected-workspace-id="selectedWorkspaceId"
        :is-probe-expired="isProbeExpired"
        :submitting="submitting"
        :is-workspace-selectable="isWorkspaceSelectable"
        :format-workspace-seats="formatWorkspaceSeats"
        :workspace-disabled-reason="workspaceDisabledReason"
        :team-role-label="teamRoleLabel"
        :team-role-tone="teamRoleTone"
        @select-workspace="selectWorkspace"
      />

      <TeamBindingOptions
        v-model:display-name-input="displayNameInput"
        v-model:planned-limit-input="plannedLimitInput"
        :is-change-manager="isChangeManager"
        :probe="probe"
        :selected-workspace="selectedWorkspace"
        :submitting="submitting"
      />

      <!-- 提交错误与重复绑定提示 -->
      <div v-if="formError" class="tm-banner tm-banner--danger" role="alert">
        <div class="tm-banner__copy">{{ formError }}</div>
        <button
          v-if="conflictExistingTeamId"
          type="button"
          class="tm-btn tm-btn--soft tm-btn--sm"
          @click="emit('openExistingTeam', conflictExistingTeamId!)"
        >
          打开已绑定 Team
        </button>
      </div>
    </div>

    <div class="tm-dialog__foot">
      <span class="tm-field__hint">
        <template v-if="isChangeManager">
          仅更新本地执行管理身份，不自动退出或修改原有成员事实
        </template>
        <template v-else>
          确认绑定后将立即入队后台首次成员与邀请同步任务
        </template>
      </span>
      <div class="tm-dialog__foot-right">
        <button
          type="button"
          class="tm-btn"
          :disabled="submitting"
          @click="requestClose"
        >
          取消
        </button>
        <button
          type="button"
          class="tm-btn tm-btn--primary"
          :disabled="!canSubmit"
          @click="submit"
        >
          {{
            submitting
              ? '提交中…'
              : isChangeManager
                ? '确认更换母号'
                : '确认绑定工作区'
          }}
        </button>
      </div>
    </div>
  </dialog>
</template>
