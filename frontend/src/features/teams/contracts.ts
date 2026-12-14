/** Team 领域展示与宿主契约，HTTP 类型和解析由 API 层拥有。 */
import type { components } from '../../api/teams-schema';
import type { TeamDecimalId, TeamDTO, TeamMemberDTO } from '../../api/teams/contracts';

type Schemas = components['schemas'];

// 保留原导入入口，已有页面与外部调用方可逐步迁移。
export type {
  TeamDecimalId,
  TeamRole,
  TeamSyncStatus,
  TeamCapacityBasis,
  BindingProbeStatus,
  BindingProbeStage,
  TeamMembershipState,
  TeamInvitationState,
  TeamExecutionStatus,
  TeamJoinStage,
  TeamErrorSummary,
  TeamActionAvailability,
  TeamManagerAccountSummary,
  TeamCapacitySummary,
  TeamDTO,
  TeamWorkspaceAvailability,
  TeamListResponse,
  TeamDetailResponse,
  BindingProbeWorkspaceDTO,
  BindingWorkspaceDTO,
  BindingProbeCreateResponse,
  BindingProbeDTO,
  TeamSyncActionResponse,
  TeamCreatePayload,
  TeamCreateResponse,
  TeamPatchPayload,
  TeamPatchResponse,
  TeamDeletePayload,
  TeamDeleteResponse,
  TeamSyncBulkItem,
  TeamSyncBulkResponse,
  TeamMemberDTO,
  TeamMembersListResponse,
  TeamMemberRolesPayload,
  TeamMemberLeavePayload,
  TeamMemberRemovePayload,
  TeamMemberTargetRole,
  TeamInvitationDTO,
  TeamInvitationsListResponse,
  CandidateEligibilityState,
  TeamCandidateDTO,
  TeamCandidatesListResponse,
  CandidateResolveResponse,
  CandidateResolveAmbiguousItem,
  JoinPreviewTargetPayload,
  JoinPreviewCounts,
  JoinPreviewCapacity,
  JoinPreviewResponse,
  JoinSubmitPayload,
  ExternalInvitationPayload,
  JoinRequestDTO,
  JoinRequestItemDTO,
  JoinRequestItemsResponse,
  InvitationActionResponse,
  InvitationBulkActionResponse,
  TeamListQuery,
  TeamMembersQuery,
  TeamInvitationsQuery,
  TeamCandidatesQuery,
  JoinRequestItemsQuery,
} from '../../api/teams/contracts';
export { teamDecimalId, optionalTeamDecimalId } from '../../api/teams/ids';
export { parseTeamJson } from '../../api/teams/json';

/** 供通用筛选控件展示的视图类型，各接口的 facets 仍使用各自生成类型。 */
export interface TeamFacetOption { value: string; label?: string; count: number }

export type TeamFacets = Readonly<Record<string, readonly TeamFacetOption[] | undefined>>;

/** 角色变更仅接受已核验加入且具有远端用户标识的成员。 */
export function canChangeTeamMemberRole(member: Pick<TeamMemberDTO, 'membership_state' | 'remote_user_id'>): boolean {
  return member.membership_state === 'joined' && Boolean(member.remote_user_id);
}

/** 成员自退使用其本地账号登录，现任管理母号需先完成更换。 */
export function teamMemberLeaveReason(
  member: Pick<TeamMemberDTO, 'membership_state' | 'remote_user_id' | 'account'>,
  managerAccountId?: TeamDecimalId,
): string {
  if (member.membership_state === 'left') return '成员已退出，可在任务中心查看结果或重试';
  if (member.membership_state !== 'joined') return '成员关系待确认，请先同步核验';
  if (!member.account) return '外部账号未关联本地账号，无法执行退出';
  if (managerAccountId && member.account.id === managerAccountId) return '请先更换管理母号，再退出当前管理母号';
  if (!member.remote_user_id) return '缺少远端用户标识，请先同步核验';
  return '';
}

/** 管理母号移出成员不依赖目标账号的登录材料或本地停用状态。 */
export function teamMemberRemoveReason(
  member: Pick<TeamMemberDTO, 'membership_state' | 'remote_user_id' | 'account' | 'role' | 'email'>,
  managerAccountId?: TeamDecimalId,
  managerRole?: TeamDTO['role'],
  managerEmail?: string | null,
): string {
  if (member.membership_state === 'left') return '成员已移出，可在任务中心查看结果';
  if (member.membership_state !== 'joined') return '成员关系待确认，请先同步核验';
  if ((managerAccountId && member.account?.id === managerAccountId) ||
    (managerEmail && member.email?.trim().toLowerCase() === managerEmail.trim().toLowerCase())) {
    return '请先更换管理母号，再移出当前管理母号';
  }
  if (!member.remote_user_id) return '缺少远端用户标识，请先同步核验';
  if (managerRole === 'admin' && member.role !== 'member') return '管理母号为管理员，只能移出普通成员';
  if (managerRole && !['owner', 'admin'].includes(managerRole)) return '管理母号权限待核验，请先重新核验权限';
  return '';
}

// 保留旧类型入口，账号 HTTP 传输摘要由 API 层拥有。
export type { AccountTeamMembershipBadge } from '../../api/teamBindingAccounts';

export interface TeamsNavigationState {
  tab: 'teams';
  view: 'list' | 'detail';
  team_id?: TeamDecimalId;
  section?: 'members' | 'invitations';
}

export interface TeamDialogCloseOptions {
  /** 浏览器临时隐藏时保留候选会话。 */
  preserveCandidate?: boolean;
}

export interface AccountsJoinRequestPayload {
  mode: 'explicit' | 'selection';
  accountIds?: readonly TeamDecimalId[];
  expectedEmails?: Readonly<Record<string, string>>;
  selectionId?: TeamDecimalId;
  selectionRevision?: number;
  selectedCount?: number;
  targetTeamId?: TeamDecimalId | null;
}

/** 宿主导航只传显示所需上下文，不作为后端 TeamDTO 使用。 */
export interface TeamsHostCallbacks {
  notify(message: string): void;
  formatDateTime: (value: string | null | undefined) => string;
  openTask(taskId: TeamDecimalId, runId?: TeamDecimalId | null): void;
  openTasksForTeam(teamId: TeamDecimalId, teamName?: string): void;
  openAccountDetail(accountId: TeamDecimalId): void;
  openAccountsCandidateMode(team: { team_id: TeamDecimalId; effective_name: string }): void;
  onNavigation(state: TeamsNavigationState, mode: 'push' | 'replace'): void;
}
