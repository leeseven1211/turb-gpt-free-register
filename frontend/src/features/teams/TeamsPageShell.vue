<script setup lang="ts">
import { computed, nextTick, ref, shallowRef } from 'vue';
import type { TeamsApi } from '../../api/teams';
import TeamBindModal from './TeamBindModal.vue';
import TeamCandidatePickerModal from './TeamCandidatePickerModal.vue';
import TeamDetailView from './TeamDetailView.vue';
import TeamEditModal from './TeamEditModal.vue';
import TeamExternalInviteModal from './TeamExternalInviteModal.vue';
import TeamJoinModal from './TeamJoinModal.vue';
import TeamsListView from './TeamsListView.vue';
import {
  teamDecimalId,
  type AccountsJoinRequestPayload,
  type JoinRequestDTO,
  type TeamDTO,
  type TeamDecimalId,
  type TeamsHostCallbacks,
  type TeamsNavigationState,
} from './contracts';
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

function normalizeState(next?: Partial<TeamsNavigationState>): TeamsNavigationState {
  if (next?.view === 'detail' && next.team_id) {
    return {
      tab: 'teams',
      view: 'detail',
      team_id: teamDecimalId(next.team_id, 'Team ID'),
      section: next.section === 'invitations' ? 'invitations' : 'members',
    };
  }
  return {
    tab: 'teams',
    view: 'list',
  };
}

const initialState = normalizeState(props.initialNavigation);

const visible = ref(props.initialVisible);
const view = ref<'list' | 'detail'>(initialState.view);
const activeTeamId = ref<TeamDecimalId | null>(initialState.team_id ?? null);
const activeSection = ref<'members' | 'invitations'>(initialState.section ?? 'members');
const joinRequestFilters = ref<Record<string, string>>({});
const joinRequestFilterId = computed(() => activeTeamId.value ? joinRequestFilters.value[activeTeamId.value] || '' : '');
const savedScrollY = ref(0);
const activeDetailTeam = shallowRef<TeamDTO | null>(null);

const listRef = ref<InstanceType<typeof TeamsListView> | null>(null);
const detailRef = ref<InstanceType<typeof TeamDetailView> | null>(null);

// 弹窗状态
const bindModalOpen = ref(false);
const bindModalMode = ref<'bind' | 'change_manager'>('bind');
const bindTargetTeam = shallowRef<TeamDTO | null>(null);

const editModalOpen = ref(false);
const editingTeam = shallowRef<TeamDTO | null>(null);

const candidateModalOpen = ref(false);
const candidateTeam = shallowRef<TeamDTO | null>(null);

const joinModalOpen = ref(false);
const joinInitialTeam = shallowRef<TeamDTO | null>(null);
const joinTarget = shallowRef<AccountsJoinRequestPayload | null>(null);

const externalInviteModalOpen = ref(false);
const externalInviteTeam = shallowRef<TeamDTO | null>(null);

function clearJoinRequestFilter(teamId: TeamDecimalId | null = activeTeamId.value): void {
  if (!teamId) return;
  const next = { ...joinRequestFilters.value };
  delete next[teamId];
  joinRequestFilters.value = next;
}

function navigationState(): TeamsNavigationState {
  if (view.value === 'detail' && activeTeamId.value) {
    return {
      tab: 'teams',
      view: 'detail',
      team_id: activeTeamId.value,
      section: activeSection.value,
    };
  }
  return {
    tab: 'teams',
    view: 'list',
  };
}

function navigate(
  next: Partial<TeamsNavigationState>,
  mode: 'push' | 'replace' = 'push',
  options: { emit?: boolean } = {},
): void {
  const normalized = normalizeState(next);
  const wasList = view.value === 'list';
  if (normalized.view !== 'detail' || normalized.team_id !== externalInviteTeam.value?.id) {
    externalInviteModalOpen.value = false;
  }

  if (normalized.view === 'detail' && normalized.team_id) {
    if (wasList && typeof window !== 'undefined') {
      savedScrollY.value = window.scrollY || 0;
    }
    view.value = 'detail';
    activeTeamId.value = normalized.team_id;
    activeSection.value = normalized.section ?? 'members';
    if (typeof window !== 'undefined' && wasList) {
      void nextTick(() => window.scrollTo({ top: 0 }));
    }
  } else {
    view.value = 'list';
    activeTeamId.value = null;
    activeSection.value = 'members';
    joinRequestFilters.value = {};
    activeDetailTeam.value = null;
    void nextTick(() => {
      if (typeof window !== 'undefined') {
        window.scrollTo({ top: savedScrollY.value });
      }
      void listRef.value?.refresh({ silent: true });
    });
  }

  if (options.emit !== false) {
    props.callbacks.onNavigation(navigationState(), mode);
  }
}

function handleOpenDetail(teamId: TeamDecimalId, section: 'members' | 'invitations' = 'members'): void {
  clearJoinRequestFilter(teamId);
  navigate({ view: 'detail', team_id: teamId, section }, 'push');
}

function handleBackToList(): void {
  navigate({ view: 'list' }, 'push');
}

function handleUpdateSection(section: 'members' | 'invitations'): void {
  if (activeSection.value === section) return;
  activeSection.value = section;
  props.callbacks.onNavigation(navigationState(), 'replace');
}

function openBindModal(): void {
  bindModalMode.value = 'bind';
  bindTargetTeam.value = null;
  bindModalOpen.value = true;
}

function handleOpenChangeManager(team: TeamDTO): void {
  bindModalMode.value = 'change_manager';
  bindTargetTeam.value = team;
  bindModalOpen.value = true;
}

function handleOpenEdit(team: TeamDTO): void {
  editingTeam.value = team;
  editModalOpen.value = true;
}

function handleOpenJoinFromTeam(team: TeamDTO): void {
  candidateTeam.value = team;
  candidateModalOpen.value = true;
}

function handleOpenExternalInvite(team: TeamDTO): void {
  externalInviteTeam.value = team;
  externalInviteModalOpen.value = true;
}

function openJoinFromAccounts(payload: AccountsJoinRequestPayload): void {
  joinInitialTeam.value =
    payload.targetTeamId && activeDetailTeam.value?.id === payload.targetTeamId
      ? activeDetailTeam.value
      : null;
  joinTarget.value = payload;
  joinModalOpen.value = true;
}

function handleConfirmCandidates(payload: {
  accountIds: TeamDecimalId[];
  expectedEmails: Record<string, string>;
}): void {
  const target = candidateTeam.value;
  candidateModalOpen.value = false;
  if (!target) return;
  joinInitialTeam.value = target;
  joinTarget.value = {
    mode: 'explicit',
    accountIds: payload.accountIds,
    expectedEmails: payload.expectedEmails,
    targetTeamId: target.id,
  };
  joinModalOpen.value = true;
}

function handleTeamBound(team: TeamDTO): void {
  bindModalOpen.value = false;
  void listRef.value?.refresh({ silent: true });
  navigate({ view: 'detail', team_id: team.id, section: 'members' }, 'push');
}

function handleManagerUpdated(team: TeamDTO): void {
  bindModalOpen.value = false;
  handleTeamUpdated(team);
}

function handleOpenExistingTeam(teamId: TeamDecimalId): void {
  bindModalOpen.value = false;
  navigate({ view: 'detail', team_id: teamId, section: 'members' }, 'push');
}

function handleTeamUpdated(team: TeamDTO): void {
  editModalOpen.value = false;
  if (editingTeam.value?.id === team.id) {
    editingTeam.value = team;
  }
  if (activeDetailTeam.value?.id === team.id) {
    activeDetailTeam.value = team;
  }
  if (joinInitialTeam.value?.id === team.id) {
    joinInitialTeam.value = team;
  }
  if (candidateTeam.value?.id === team.id) {
    candidateTeam.value = team;
  }
  if (externalInviteTeam.value?.id === team.id) {
    externalInviteTeam.value = team;
  }
  if (view.value === 'detail' && activeTeamId.value === team.id) {
    detailRef.value?.updateTeamSnapshot(team);
  }
  void listRef.value?.refresh({ silent: true });
}

function handleEditConflict(): void {
  if (view.value === 'detail' && activeTeamId.value) {
    void detailRef.value?.refresh({ silent: true });
  }
  void listRef.value?.refresh({ silent: true });
}

function handleJoinSubmitted(receipt: JoinRequestDTO, teamId: TeamDecimalId): void {
  joinRequestFilters.value = { ...joinRequestFilters.value, [teamId]: receipt.id };
  if (view.value === 'detail' && activeTeamId.value === teamId) {
    detailRef.value?.refreshAll();
  }
  void listRef.value?.refresh({ silent: true });
}

function handleExternalInviteSubmitted(receipt: JoinRequestDTO, teamId: TeamDecimalId): void {
  if (view.value !== 'detail' || activeTeamId.value !== teamId) return;
  externalInviteModalOpen.value = false;
  joinRequestFilters.value = { ...joinRequestFilters.value, [teamId]: receipt.id };
  navigate({ view: 'detail', team_id: teamId, section: 'invitations' }, 'replace');
  void nextTick(() => detailRef.value?.refreshAll());
  void listRef.value?.refresh({ silent: true });
}

function closeDialogs(): void {
  bindModalOpen.value = false;
  editModalOpen.value = false;
  candidateModalOpen.value = false;
  joinModalOpen.value = false;
  externalInviteModalOpen.value = false;
}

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
      @open-advanced-in-accounts="(team) => { candidateModalOpen = false; callbacks.openAccountsCandidateMode(team); }"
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
      @open-team-detail="(teamId) => { joinModalOpen = false; navigate({ view: 'detail', team_id: teamId, section: 'invitations' }, 'push'); }"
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
