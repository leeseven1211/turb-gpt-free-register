/** Team HTTP 类型直接派生自生成契约，不依赖页面或宿主。 */
import type { components, operations } from '../teams-schema';
import type { components as AccountComponents } from '../accounts-schema';

type Schemas = components['schemas'];
type AccountQuerySpec = AccountComponents['schemas']['AccountQuerySpec'];
export type TeamDecimalId = Schemas['LocalId'];
export type TeamRole = Schemas['Role'];
export type TeamSyncStatus = Schemas['LastSyncStatus'];
export type TeamCapacityBasis = Schemas['CapacityBasis'];
export type BindingProbeStatus = Schemas['ProbeStatus'];
export type BindingProbeStage = Schemas['ProbeStage'];
export type TeamMembershipState = Schemas['MembershipState'];
export type TeamInvitationState = Schemas['InvitationState'];
export type TeamExecutionStatus = Schemas['ExecutionStatus'];
export type TeamJoinStage = Schemas['JoinStage'] | null;
export type TeamErrorSummary = Schemas['ErrorInfo'];
export type TeamActionAvailability = Schemas['AllowedAction'];
export type TeamManagerAccountSummary = Schemas['AccountRef'];
export type TeamCapacitySummary = Schemas['Capacity'];
export type TeamDTO = Schemas['TeamDTO'];
export type TeamWorkspaceAvailability = Schemas['WorkspaceAvailability'];
export type TeamListResponse = Schemas['TeamList'];
export type TeamDetailResponse = Schemas['TeamDetail'];
export type BindingProbeWorkspaceDTO = Schemas['ProbeWorkspace'];
export type BindingWorkspaceDTO = Schemas['ProbeWorkspace'];
export type BindingProbeCreateResponse = Schemas['BindingProbeReceipt'];
export type BindingProbeDTO = Schemas['BindingProbeDTO'];
export type TeamSyncActionResponse = Schemas['ActionReceipt'];
export type TeamCreatePayload = Schemas['TeamCreateRequest'];
export type TeamCreateResponse = Schemas['TeamCreated'];
export type TeamPatchPayload = Schemas['TeamPatchRequest'];
export type TeamPatchResponse = Schemas['TeamUpdated'];
export type TeamDeletePayload = Schemas['TeamDeleteRequest'];
export type TeamDeleteResponse = Schemas['TeamDeleted'];
export type TeamSyncBulkItem = Schemas['SyncBulkItem'];
export type TeamSyncBulkResponse = Schemas['SyncBulkReceipt'];
export type TeamMemberDTO = Schemas['MemberDTO'];
export type TeamMembersListResponse = Schemas['MemberList'];
export type TeamMemberRolesPayload = Schemas['MemberRolesRequest'];
export type TeamMemberLeavePayload = Schemas['MemberLeaveRequest'];
export type TeamMemberRemovePayload = Schemas['MemberRemoveRequest'];
export type TeamMemberTargetRole = TeamMemberRolesPayload['role'];
export type TeamInvitationDTO = Schemas['InvitationDTO'];
export type TeamInvitationsListResponse = Schemas['InvitationList'];
export type CandidateEligibilityState = Schemas['CandidateCategory'];
export type TeamCandidateDTO = Schemas['CandidateDTO'];
export type TeamCandidatesListResponse = Schemas['CandidateList'];
export type CandidateResolveResponse = Schemas['CandidateResolveResult'];
export type CandidateResolveAmbiguousItem = Pick<Schemas['CandidateResolveItem'], 'input' | 'candidates'>;
export type JoinPreviewTargetPayload = Schemas['JoinPreviewRequest'];
export type JoinPreviewCounts = Schemas['PreviewCounts'];
export type JoinPreviewCapacity = Schemas['Capacity'];
export type JoinPreviewResponse = Schemas['JoinPreviewDTO'];
export type JoinSubmitPayload = Schemas['JoinRequest'];
export type ExternalInvitationPayload = Schemas['ExternalInvitationRequest'];
export type JoinRequestDTO = Schemas['JoinRequestDTO'];
export type JoinRequestItemDTO = Schemas['JoinItemDTO'];
export type JoinRequestItemsResponse = Schemas['JoinRequestItems'];
export type InvitationActionResponse = Schemas['JoinRequestDTO'];
export type InvitationBulkActionResponse = Schemas['JoinRequestDTO'];
/** 查询字段复用实际 HTTP 参数；默认值由服务端填写，调用方可以省略。 */
export type TeamListQuery = NonNullable<operations['listTeams']['parameters']['query']>;
export type TeamMembersQuery = NonNullable<operations['listTeamMembers']['parameters']['query']>;
export type TeamInvitationsQuery = NonNullable<operations['listTeamInvitations']['parameters']['query']>;
export type TeamCandidatesQuery = NonNullable<operations['listTeamCandidates']['parameters']['query']>;
export type JoinRequestItemsQuery = NonNullable<operations['getTeamJoinRequest']['parameters']['query']>;

export interface FrozenTeamSelection {
  selection_id: TeamDecimalId;
  selection_revision: number;
  matched_count: number;
}

export interface TeamsApi {
  list(query: TeamListQuery, signal?: AbortSignal): Promise<TeamListResponse>;
  detail(teamId: TeamDecimalId, signal?: AbortSignal): Promise<TeamDetailResponse>;
  createBindingProbe(
    payload: { manager_account_id: TeamDecimalId; target_workspace_id?: string },
    signal?: AbortSignal,
  ): Promise<BindingProbeCreateResponse>;
  getBindingProbe(probeId: TeamDecimalId, signal?: AbortSignal): Promise<BindingProbeDTO>;
  createTeam(payload: TeamCreatePayload, signal?: AbortSignal): Promise<TeamCreateResponse>;
  updateTeam(
    teamId: TeamDecimalId,
    payload: TeamPatchPayload,
    signal?: AbortSignal,
  ): Promise<TeamPatchResponse>;
  deleteTeam(
    teamId: TeamDecimalId,
    payload: TeamDeletePayload,
    signal?: AbortSignal,
  ): Promise<TeamDeleteResponse>;
  syncTeam(teamId: TeamDecimalId, signal?: AbortSignal): Promise<TeamSyncActionResponse>;
  syncTeamsBulk(teamIds: readonly TeamDecimalId[], signal?: AbortSignal): Promise<TeamSyncBulkResponse>;
  reverifyTeam(teamId: TeamDecimalId, signal?: AbortSignal): Promise<TeamSyncActionResponse>;
  listMembers(
    teamId: TeamDecimalId,
    query: TeamMembersQuery,
    signal?: AbortSignal,
  ): Promise<TeamMembersListResponse>;
  changeMemberRoles(
    teamId: TeamDecimalId,
    payload: TeamMemberRolesPayload,
    signal?: AbortSignal,
  ): Promise<TeamSyncActionResponse>;
  leaveMembers(
    teamId: TeamDecimalId,
    payload: TeamMemberLeavePayload,
    signal?: AbortSignal,
  ): Promise<TeamSyncActionResponse>;
  removeMembers(
    teamId: TeamDecimalId,
    payload: TeamMemberRemovePayload,
    signal?: AbortSignal,
  ): Promise<TeamSyncActionResponse>;
  listInvitations(
    teamId: TeamDecimalId,
    query: TeamInvitationsQuery,
    signal?: AbortSignal,
  ): Promise<TeamInvitationsListResponse>;
  getInvitation(
    teamId: TeamDecimalId,
    invitationId: TeamDecimalId,
    signal?: AbortSignal,
  ): Promise<TeamInvitationDTO>;
  listCandidates(
    teamId: TeamDecimalId,
    query: TeamCandidatesQuery,
    signal?: AbortSignal,
  ): Promise<TeamCandidatesListResponse>;
  resolveCandidates(
    teamId: TeamDecimalId,
    values: readonly string[],
    signal?: AbortSignal,
  ): Promise<CandidateResolveResponse>;
  previewJoin(
    teamId: TeamDecimalId,
    payload: JoinPreviewTargetPayload,
    signal?: AbortSignal,
  ): Promise<JoinPreviewResponse>;
  submitJoin(
    teamId: TeamDecimalId,
    payload: JoinSubmitPayload,
    signal?: AbortSignal,
  ): Promise<JoinRequestDTO>;
  inviteExternal(
    teamId: TeamDecimalId,
    payload: ExternalInvitationPayload,
    signal?: AbortSignal,
  ): Promise<JoinRequestDTO>;
  getJoinRequest(
    teamId: TeamDecimalId,
    joinRequestId: TeamDecimalId,
    query?: JoinRequestItemsQuery,
    signal?: AbortSignal,
  ): Promise<JoinRequestItemsResponse>;
  continueInvitation(
    teamId: TeamDecimalId,
    invitationId: TeamDecimalId,
    signal?: AbortSignal,
  ): Promise<InvitationActionResponse>;
  retryInvitation(
    teamId: TeamDecimalId,
    invitationId: TeamDecimalId,
    signal?: AbortSignal,
  ): Promise<InvitationActionResponse>;
  continueInvitationsBulk(
    teamId: TeamDecimalId,
    invitationIds: readonly TeamDecimalId[],
    signal?: AbortSignal,
  ): Promise<InvitationBulkActionResponse>;
  retryInvitationsBulk(
    teamId: TeamDecimalId,
    invitationIds: readonly TeamDecimalId[],
    signal?: AbortSignal,
  ): Promise<InvitationBulkActionResponse>;
  freezeAccountSelection(
    teamId: TeamDecimalId,
    query: AccountQuerySpec,
    signal?: AbortSignal,
  ): Promise<FrozenTeamSelection>;
}
