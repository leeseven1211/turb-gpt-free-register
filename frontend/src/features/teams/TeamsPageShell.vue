<script setup lang="ts">
import { ref, watch } from 'vue';
import { ensureDiagnosticLabels } from '../../shared/diagnosticLabels';
import type { TeamsApi } from '../../api/teams';
import TeamBindModal from './TeamBindModal.vue';
import TeamCandidatePickerModal from './TeamCandidatePickerModal.vue';
import TeamDetailView from './TeamDetailView.vue';
import TeamEditModal from './TeamEditModal.vue';
import TeamExternalInviteModal from './TeamExternalInviteModal.vue';
import TeamJoinModal from './TeamJoinModal.vue';
import TeamsListView from './TeamsListView.vue';
import { type TeamsHostCallbacks, type TeamsNavigationState } from './contracts';
import { useTeamsNavigation } from './useTeamsNavigation';
import { useTeamModalSessions } from './useTeamModalSessions';
import './teams.css';

const props = withDefaults(
  defineProps<{
    api: TeamsApi;
    callbacks: TeamsHostCallbacks;
    initialNavigation?: Partial<TeamsNavigationState>;
    initialVisible?: boolean;
  }>(),
  {
    initialVisible: true,
  },
);

const visible = ref(props.initialVisible);
watch(
  visible,
  (next) => {
    if (next) void ensureDiagnosticLabels().catch(() => {});
  },
  { immediate: true },
);
const listRef = ref<InstanceType<typeof TeamsListView> | null>(null);
const detailRef = ref<InstanceType<typeof TeamDetailView> | null>(null);

const navigation = useTeamsNavigation({
  initialNavigation: props.initialNavigation,
  callbacks: () => props.callbacks,
  listRef,
  closeExternalInviteForNavigation: (next) => modalSessions.closeExternalInviteForNavigation(next),
});
const {
  view,
  activeTeamId,
  activeSection,
  joinRequestFilterId,
  activeDetailTeam,
  clearJoinRequestFilter,
  navigationState,
  navigate,
  handleOpenDetail,
  handleBackToList,
  handleUpdateSection,
} = navigation;

const modalSessions = useTeamModalSessions({ navigation, listRef, detailRef });
const {
  bindModalOpen,
  bindModalMode,
  bindTargetTeam,
  editModalOpen,
  editingTeam,
  candidateModalOpen,
  candidateTeam,
  joinModalOpen,
  joinInitialTeam,
  joinTarget,
  externalInviteModalOpen,
  externalInviteTeam,
  openBindModal,
  handleOpenChangeManager,
  handleOpenEdit,
  handleOpenJoinFromTeam,
  handleOpenExternalInvite,
  openJoinFromAccounts,
  handleConfirmCandidates,
  handleTeamBound,
  handleManagerUpdated,
  handleOpenExistingTeam,
  handleTeamUpdated,
  handleEditConflict,
  handleJoinSubmitted,
  handleExternalInviteSubmitted,
  closeDialogs,
} = modalSessions;

function setVisible(nextVisible: boolean): void {
  visible.value = nextVisible;
}

async function refresh(): Promise<void> {
  if (view.value === 'detail' && activeTeamId.value) {
    detailRef.value?.refreshAll();
    return;
  }
  await listRef.value?.refresh();
}

defineExpose({
  setVisible,
  navigate,
  navigationState,
  openJoinFromAccounts,
  openBindModal,
  closeDialogs,
  refresh,
});
</script>

<template>
  <div class="tm-page-shell">
    <TeamsListView
      v-show="view === 'list'"
      ref="listRef"
      :api="api"
      :visible="visible && view === 'list'"
      :callbacks="callbacks"
      @open-detail="handleOpenDetail"
      @open-bind="openBindModal"
      @open-edit="handleOpenEdit"
      @open-change-manager="handleOpenChangeManager"
      @open-join="handleOpenJoinFromTeam"
    />

    <TeamDetailView
      v-if="view === 'detail' && activeTeamId"
      ref="detailRef"
      :api="api"
      :team-id="activeTeamId"
      :section="activeSection"
      :visible="visible && view === 'detail'"
      :callbacks="callbacks"
      :join-request-id="joinRequestFilterId"
      @back="handleBackToList"
      @update:section="handleUpdateSection"
      @open-edit="handleOpenEdit"
      @open-change-manager="handleOpenChangeManager"
      @open-join="handleOpenJoinFromTeam"
      @open-external-invite="handleOpenExternalInvite"
      @team-loaded="activeDetailTeam = $event"
      @clear-join-request="clearJoinRequestFilter()"
    />

    <TeamBindModal
      :open="bindModalOpen"
      :api="api"
      :mode="bindModalMode"
      :team="bindTargetTeam"
      :visible="visible"
      @close="bindModalOpen = false"
      @bound="handleTeamBound"
      @manager-updated="handleManagerUpdated"
      @open-existing-team="handleOpenExistingTeam"
      @notify="callbacks.notify"
    />

    <TeamEditModal
      :open="editModalOpen"
      :api="api"
      :team="editingTeam"
      :visible="visible"
      @close="editModalOpen = false"
      @updated="handleTeamUpdated"
      @conflict="handleEditConflict"
      @notify="callbacks.notify"
    />

    <TeamCandidatePickerModal
      :open="candidateModalOpen"
      :api="api"
      :team="candidateTeam"
      :visible="visible"
      @close="candidateModalOpen = false"
      @confirm-candidates="handleConfirmCandidates"
      @open-advanced-in-accounts="
        (team) => {
          candidateModalOpen = false;
          callbacks.openAccountsCandidateMode(team);
        }
      "
      @notify="callbacks.notify"
    />

    <TeamJoinModal
      :open="joinModalOpen"
      :api="api"
      :initial-team="joinInitialTeam"
      :target="joinTarget"
      :visible="visible"
      :format-date-time="callbacks.formatDateTime"
      @close="joinModalOpen = false"
      @submitted="handleJoinSubmitted"
      @open-task="(taskId, runId) => callbacks.openTask(taskId, runId)"
      @open-team-detail="
        (teamId) => {
          joinModalOpen = false;
          navigate({ view: 'detail', team_id: teamId, section: 'invitations' }, 'push');
        }
      "
      @team-updated="handleTeamUpdated"
      @notify="callbacks.notify"
    />

    <TeamExternalInviteModal
      :open="externalInviteModalOpen"
      :api="api"
      :team="externalInviteTeam"
      :visible="visible"
      @close="externalInviteModalOpen = false"
      @submitted="handleExternalInviteSubmitted"
      @notify="callbacks.notify"
    />
  </div>
</template>
