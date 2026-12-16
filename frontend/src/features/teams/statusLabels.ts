/** Team 业务事实、执行状态与未知容量的中文展示。 */
import type { TeamDTO, TeamRole } from './contracts';
import type { BadgeTone } from './statusReasonLabels';

export {
  TEAM_REASON_LABELS,
  teamAvailabilityLabel,
  teamAvailabilityReason,
  teamAvailabilityTone,
  teamReasonLabel,
  teamSyncFailureReason,
  type BadgeTone,
} from './statusReasonLabels';

export {
  CANDIDATE_ELIGIBILITY_BADGES,
  TEAM_ACTIVE_EXECUTION_STATUSES,
  TEAM_EXECUTION_LABELS,
  TEAM_INVITATION_LABELS,
  TEAM_JOIN_STAGE_LABELS,
  TEAM_MEMBERSHIP_LABELS,
  formatInvitationBusinessFacts,
  formatInvitationExecutionFacts,
  formatInvitationResultSummary,
  isInviteOnlyInvitation,
  teamExecutionLabel,
  teamExecutionTone,
  teamInvitationStateLabel,
  teamJoinStageLabel,
  teamMembershipLabel,
  teamMembershipTone,
} from './invitationPresentation';

export function teamDisplayName(team: Pick<TeamDTO, 'display_name' | 'name' | 'workspace_id'>): string {
  return team.display_name || team.name || team.workspace_id;
}

export function teamEffectiveLimit(
  team: Pick<TeamDTO, 'purchased_seats' | 'planned_member_limit'>,
): number | null {
  if (team.purchased_seats !== null) {
    return team.planned_member_limit === null
      ? team.purchased_seats
      : Math.min(team.purchased_seats, team.planned_member_limit);
  }
  return team.planned_member_limit;
}

export const TEAM_ROLE_LABELS: Readonly<Record<TeamRole, string>> = Object.freeze({
  owner: '所有者',
  admin: '管理员',
  member: '成员',
  unknown: '待核验',
});

export function teamRoleLabel(role?: string | null): string {
  return TEAM_ROLE_LABELS[role as TeamRole] || '待核验';
}

export function teamRoleTone(role?: string | null): BadgeTone {
  return role === 'owner'
    ? 'active'
    : role === 'admin'
      ? 'success'
      : role === 'unknown'
        ? 'warning'
        : 'neutral';
}

export const TEAM_SYNC_LABELS: Readonly<Record<string, string>> = Object.freeze({
  never: '未同步',
  queued: '排队同步',
  running: '同步中',
  success: '已同步',
  partial_success: '部分同步',
  failed: '同步失败',
  interrupted: '同步中断',
});

export function teamSyncLabel(status?: string | null): string {
  return TEAM_SYNC_LABELS[status || 'never'] || '待同步';
}

export function teamSyncTone(status?: string | null): BadgeTone {
  return status === 'success'
    ? 'success'
    : status === 'queued' || status === 'running'
      ? 'active'
      : status === 'failed'
        ? 'danger'
        : status === 'partial_success' || status === 'interrupted'
          ? 'warning'
          : 'neutral';
}

export const TEAM_PROBE_STAGE_STEPS = Object.freeze([
  { key: 'queued', label: '排队等待' },
  { key: 'manager_auth', label: '母号认证' },
  { key: 'workspace_discovery', label: '发现工作区' },
  { key: 'permission_check', label: '核验管理权限' },
]);

export const TEAM_CAPACITY_BASIS_LABELS: Readonly<Record<string, string>> = Object.freeze({
  purchased_seats: '已购席位',
  planned_member_limit: '本地计划上限',
  unavailable: '席位待确认',
});

export function teamCapacityBasisLabel(basis?: string | null): string {
  return TEAM_CAPACITY_BASIS_LABELS[basis || 'unavailable'] || '席位待确认';
}

export function formatNullableCount(
  value: number | null | undefined,
  nullText = '待同步',
  suffix = '',
): string {
  return value === null || value === undefined || !Number.isFinite(value) ? nullText : `${value}${suffix}`;
}

/** 列表和详情没有去重占位并集，余量留待加入预检核算。 */
export function formatSeatLimitDisplay(team: Pick<TeamDTO, 'purchased_seats' | 'planned_member_limit'>): {
  primary: string;
  secondary: string;
  tone: BadgeTone;
} {
  const limit = teamEffectiveLimit(team);
  return {
    primary: `已购${team.purchased_seats === null ? '未返回' : ` ${team.purchased_seats} 席`}${team.planned_member_limit === null ? '' : ` · 上限 ${team.planned_member_limit}`}`,
    secondary: limit === null ? '需设本地上限' : '余量待预检',
    tone: limit === null ? 'warning' : 'neutral',
  };
}

export function workspaceAvatarHue(seed: string): number {
  let hash = 0;
  for (const char of String(seed || 'team')) hash = ((hash << 5) - hash + char.charCodeAt(0)) | 0;
  return [226, 202, 168, 258, 190, 240, 152, 28][Math.abs(hash) % 8]!;
}

export function workspaceInitials(name: string): string {
  const text = String(name || '').trim();
  if (!text) return 'TM';
  const words = text.split(/[\s\-_·]+/).filter(Boolean);
  return (
    words.length >= 2
      ? Array.from(words[0]!)[0]! + Array.from(words[1]!)[0]!
      : Array.from(text).slice(0, 2).join('')
  ).toUpperCase();
}

export function isTeamActivelyRunning(
  team: Pick<TeamDTO, 'last_sync_status' | 'processing_count'> | null | undefined,
): boolean {
  return Boolean(
    team &&
    (team.last_sync_status === 'queued' ||
      team.last_sync_status === 'running' ||
      (team.processing_count ?? 0) > 0),
  );
}

export function computeCapacityPercentage(cap: {
  effective_limit: number | null;
  occupied_count: number | null;
}): number | null {
  return cap.effective_limit === null || cap.effective_limit <= 0 || cap.occupied_count === null
    ? null
    : Math.min(100, Math.max(0, Math.round((cap.occupied_count / cap.effective_limit) * 100)));
}
