import { computed, ref } from 'vue';
import type { LocalAccountOption } from '../../api/teamBindingAccounts';
import type { TeamsApi } from '../../api/teams';
import type { BindingProbeDTO, BindingProbeWorkspaceDTO, TeamDTO, TeamDecimalId } from './contracts';

export interface TeamBindingProps {
  open: boolean;
  api: TeamsApi;
  mode: 'bind' | 'change_manager';
  team?: TeamDTO | null;
  visible: boolean;
}

export interface TeamBindingEmit {
  (event: 'close'): void;
  (event: 'bound', team: TeamDTO): void;
  (event: 'managerUpdated', team: TeamDTO): void;
  (event: 'openExistingTeam', teamId: string): void;
  (event: 'notify', message: string): void;
}

export const PROBE_STAGE_STEPS = [
  { key: 'queued', label: '排队等待' },
  { key: 'manager_auth', label: '母号认证' },
  { key: 'workspace_discovery', label: '发现工作区' },
  { key: 'permission_check', label: '核验管理权限' },
];

export function isAbortError(err: unknown): boolean {
  return err instanceof DOMException && err.name === 'AbortError';
}

export function formatWorkspaceSeats(seats: number | null | undefined): string {
  if (seats === null || seats === undefined || !Number.isFinite(seats)) {
    return '未返回席位';
  }
  return `已购 ${seats} 席`;
}

export function createTeamBindingState(props: TeamBindingProps) {
  const searchQuery = ref('');
  const accountsLoading = ref(false);
  const accountsError = ref('');
  const accounts = ref<LocalAccountOption[]>([]);
  const selectedAccountId = ref<TeamDecimalId | null>(null);
  const localManagerTeamsByAccountId = ref<Record<string, TeamDTO[]>>({});
  const managerAssociationsLoading = ref(false);
  const managerAssociationsError = ref('');
  const probe = ref<BindingProbeDTO | null>(null);
  const probeLoading = ref(false);
  const probeError = ref('');
  const selectedWorkspaceId = ref<string>('');
  const nowMs = ref(Date.now());
  const displayNameInput = ref('');
  const plannedLimitInput = ref('');
  const formError = ref('');
  const submitting = ref(false);
  const conflictExistingTeamId = ref<TeamDecimalId | null>(null);
  const forceProbeExpired = ref(false);
  const dialogSession = { value: 0 };

  const isActiveDialog = computed(() => props.open && props.visible);

  const isChangeManager = computed(() => props.mode === 'change_manager');

  const selectedAccount = computed(
    () => accounts.value.find(acc => acc.id === selectedAccountId.value) ?? null,
  );

  const isProbeRunning = computed(
    () =>
      probeLoading.value ||
      probe.value?.status === 'queued' ||
      probe.value?.status === 'running',
  );

  const isProbeExpired = computed(() => {
    if (forceProbeExpired.value) return true;
    if (!probe.value) return false;
    if (!probe.value.expires_at) return false;
    const expiresMs = Date.parse(probe.value.expires_at);
    return Number.isFinite(expiresMs) && expiresMs <= nowMs.value;
  });

  const selectedWorkspace = computed(
    () =>
      probe.value?.workspaces.find(ws => ws.workspace_id === selectedWorkspaceId.value) ??
      null,
  );

  const probeStageIndex = computed(() => {
    const current = probe.value;
    if (!current) return -1;
    if (current.status === 'success' || current.stage === 'complete') {
      return PROBE_STAGE_STEPS.length;
    }
    const idx = PROBE_STAGE_STEPS.findIndex(step => step.key === current.stage);
    if (idx >= 0) return idx;
    return current.status === 'queued' ? 0 : 1;
  });

  const canSubmit = computed(() => {
    if (submitting.value || isProbeRunning.value || isProbeExpired.value) return false;
    if (!probe.value || probe.value.status !== 'success') return false;
    if (probe.value.manager_account.id !== selectedAccountId.value) return false;
    const ws = selectedWorkspace.value;
    if (!ws || !isWorkspaceSelectable(ws)) return false;
    if (isChangeManager.value && !props.team) return false;
    return true;
  });

  function isCurrentManager(acc: LocalAccountOption): boolean {
    return (
      isChangeManager.value &&
      props.team?.manager_account.id === acc.id
    );
  }

  function isWorkspaceSelectable(ws: BindingProbeWorkspaceDTO): boolean {
    return ws.workspace_type === 'team' && ws.can_manage === true &&
      (!isChangeManager.value || ws.workspace_id === props.team?.workspace_id);
  }

  function workspaceDisabledReason(ws: BindingProbeWorkspaceDTO): string {
    if (ws.workspace_type !== 'team') return '尚未确认是 Team 工作区';
    if (ws.can_manage !== true) return '母号管理权限尚未确认';
    if (isChangeManager.value && ws.workspace_id !== props.team?.workspace_id) return '更换母号仅核验当前工作区';
    return '当前工作区不可选';
  }

  function stepClass(index: number): Record<string, boolean> {
    const currentIdx = probeStageIndex.value;
    if (probe.value?.status === 'success') {
      return { 'is-done': true };
    }
    if (index < currentIdx) {
      return { 'is-done': true };
    }
    if (index === currentIdx && isProbeRunning.value) {
      return { 'is-current': true };
    }
    return {};
  }

  return {
    searchQuery,
    accountsLoading,
    accountsError,
    accounts,
    selectedAccountId,
    localManagerTeamsByAccountId,
    managerAssociationsLoading,
    managerAssociationsError,
    probe,
    probeLoading,
    probeError,
    selectedWorkspaceId,
    nowMs,
    displayNameInput,
    plannedLimitInput,
    formError,
    submitting,
    conflictExistingTeamId,
    forceProbeExpired,
    isActiveDialog,
    isChangeManager,
    selectedAccount,
    isProbeRunning,
    isProbeExpired,
    selectedWorkspace,
    probeStageIndex,
    canSubmit,
    isCurrentManager,
    isWorkspaceSelectable,
    workspaceDisabledReason,
    stepClass,
    dialogSession,
  };
}

export type TeamBindingState = ReturnType<typeof createTeamBindingState>;
