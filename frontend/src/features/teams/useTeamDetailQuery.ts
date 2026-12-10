import { computed, ref, shallowRef } from 'vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamDecimalId, TeamDetailResponse } from './contracts';
import { formatSeatLimitDisplay, teamReasonLabel } from './statusLabels';

interface TeamDetailQueryProps {
  api: TeamsApi;
  teamId: TeamDecimalId;
  visible: boolean;
}

export function useTeamDetailQuery(props: TeamDetailQueryProps, onTeamLoaded: (team: TeamDTO) => void) {
  const detail = shallowRef<TeamDetailResponse | null>(null);
  const loading = ref(false);
  const error = ref('');

  let activeController: AbortController | null = null;
  let requestSeq = 0;

  const team = computed(() => detail.value?.team ?? null);
  const actions = computed(() => detail.value?.actions ?? null);
  const permissionVerifiedAt = computed(() => detail.value?.permission_verified_at ?? null);

  const showPermissionBanner = computed(() => {
    if (!team.value || !actions.value) return false;
    const code = actions.value.join.reason_code;
    return code === 'team_permission_denied' || code === 'team_auth_required';
  });

  const permissionBannerMessage = computed(() => {
    if (actions.value?.join.reason_code) return teamReasonLabel(actions.value.join.reason_code);
    return '当前管理母号缺少管理权限或登录态已失效，暂不可执行邀请操作。';
  });

  const joinButtonDisabled = computed(() => {
    const joinAction = actions.value?.join;
    if (!joinAction) return true;
    if (joinAction.enabled) return false;
    return joinAction.reason_code !== 'team_limit_required';
  });

  const joinButtonTitle = computed(() => {
    const joinAction = actions.value?.join;
    if (!joinAction) return '正在读取工作区操作状态';
    if (joinAction.enabled) return '从现有账号选择成员并自动邀请入组';
    if (joinAction.reason_code === 'team_limit_required') {
      return '当前未返回已购席位，点击可先配置本地上限或选人并设置上限';
    }
    return teamReasonLabel(joinAction.reason_code);
  });

  const externalInviteAction = computed(() => actions.value?.invite_external);
  const externalInviteTitle = computed(() => {
    const action = externalInviteAction.value;
    if (!action) return '正在读取外部邀请操作状态';
    return action.enabled ? '向外部邮箱发送工作区邀请，由对方自行接受' : teamReasonLabel(action.reason_code);
  });

  const seatDisplay = computed(() => (team.value ? formatSeatLimitDisplay(team.value) : null));

  async function fetchDetail(options: { silent?: boolean } = {}): Promise<boolean> {
    if (!props.visible) return false;
    if (!props.teamId) return false;
    activeController?.abort();
    const controller = new AbortController();
    activeController = controller;
    const seq = ++requestSeq;

    if (!options.silent) {
      loading.value = true;
    }
    error.value = '';

    try {
      const res = await props.api.detail(props.teamId, controller.signal);
      if (seq !== requestSeq) return false;
      detail.value = res;
      onTeamLoaded(res.team);
      return true;
    } catch (err) {
      if (controller.signal.aborted || seq !== requestSeq) return false;
      const message = err instanceof Error ? err.message : '加载工作区详情失败';
      if (!options.silent || !detail.value) {
        error.value = message;
      }
      return false;
    } finally {
      if (activeController === controller) {
        activeController = null;
      }
      if (seq === requestSeq) {
        loading.value = false;
      }
    }
  }

  function clearSnapshot(): void {
    detail.value = null;
  }

  function clearError(): void {
    error.value = '';
  }

  function abortDetail(): void {
    activeController?.abort();
  }

  function invalidateDetail(): void {
    activeController = null;
    requestSeq += 1;
    loading.value = false;
  }

  function updateTeamSnapshot(nextTeam: TeamDTO): void {
    if (detail.value && detail.value.team.id === nextTeam.id) {
      detail.value = { ...detail.value, team: nextTeam };
    }
    void fetchDetail({ silent: true });
  }

  return {
    loading,
    error,
    team,
    actions,
    permissionVerifiedAt,
    showPermissionBanner,
    permissionBannerMessage,
    joinButtonDisabled,
    joinButtonTitle,
    externalInviteAction,
    externalInviteTitle,
    seatDisplay,
    fetchDetail,
    clearSnapshot,
    clearError,
    abortDetail,
    invalidateDetail,
    updateTeamSnapshot,
  };
}
