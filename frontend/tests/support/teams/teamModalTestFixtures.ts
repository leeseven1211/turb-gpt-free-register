import { afterEach, beforeEach, vi } from 'vitest';
import type { TeamsApi } from '../../../src/api/teams';
import type { CandidateResolveResponse, TeamDTO } from '../../../src/features/teams/contracts';

export function pendingResponse<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((resolvePromise, rejectPromise) => {
    resolve = resolvePromise;
    reject = rejectPromise;
  });
  return { promise, resolve, reject };
}

export function resolvedCandidate(accountId: string, email: string): CandidateResolveResponse {
  return {
    requested_count: 1,
    unique_count: 1,
    duplicate_count: 0,
    items: [
      {
        input: accountId,
        match_status: 'matched',
        reason_code: null,
        candidates: [
          {
            account: { id: accountId, email, archived: false },
            category: 'new',
            auth_capability: 'available',
            has_access_token: true,
            has_password: true,
            totp_enabled: true,
            email_status: 'unmarked',
            other_teams: [],
            disabled: false,
            reason_code: null,
          },
        ],
      },
    ],
  };
}

function polyfillDialog() {
  if (!HTMLDialogElement.prototype.showModal) {
    HTMLDialogElement.prototype.showModal = function showModal() {
      this.setAttribute('open', '');
    };
  }
  if (!HTMLDialogElement.prototype.close) {
    HTMLDialogElement.prototype.close = function close() {
      this.removeAttribute('open');
    };
  }
}

const sampleTeam: TeamDTO = {
  id: '9007199254740993',
  revision: 4,
  workspace_id: 'ws-alpha-01',
  name: 'Alpha Studio',
  display_name: 'Alpha 研发组',
  manager_account: { id: '1001', email: 'owner@example.test', archived: true },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 8,
  confirmed_member_count: 5,
  pending_invite_count: 1,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: '2026-11-27T14:00:00Z',
};

export function createStubTeamsApi(overrides: Partial<TeamsApi> = {}): TeamsApi {
  const base: TeamsApi = {
    deleteTeam: vi.fn<TeamsApi['deleteTeam']>(async (teamId) => ({ team_id: teamId, deleted: true })),
    list: vi.fn<TeamsApi['list']>(async () => ({
      items: [sampleTeam],
      total: 1,
      page: 1,
      page_size: 20,
      revision: 'teams:1',
    })),
    detail: vi.fn<TeamsApi['detail']>(async () => ({
      team: sampleTeam,
      actions: {
        sync: { enabled: true, reason_code: null },
        reverify: { enabled: true, reason_code: null },
        join: { enabled: true, reason_code: null },
      },
      permission_verified_at: '2026-11-27T14:00:00Z',
    })),
    createBindingProbe: vi.fn<TeamsApi['createBindingProbe']>(async () => ({
      probe_id: '8801',
      status: 'running',
      task_id: '5100',
      run_id: '6100',
    })),
    getBindingProbe: vi.fn<TeamsApi['getBindingProbe']>(async () => ({
      id: '8801',
      revision: 7,
      manager_account: { id: '9007199254740999', email: 'manager@example.test', archived: true },
      status: 'success',
      stage: 'complete',
      task_id: '5100',
      run_id: '6100',
      completed_at: '2026-11-27T14:00:00Z',
      expires_at: '2099-01-01T00:00:00Z',
      suggested_workspace_id: 'ws-new-01',
      workspaces: [
        {
          workspace_id: 'ws-new-01',
          workspace_type: 'team',
          name: 'New Team Workspace',
          role: 'owner',
          can_manage: true,
          purchased_seats: null,
          capabilities: { read_members: true, read_invitations: true, invite_members: null },
        },
      ],
      error_info: null,
    })),
    createTeam: vi.fn<TeamsApi['createTeam']>(async () => ({
      team: sampleTeam,
      sync: {
        accepted: true,
        reused: false,
        team_id: sampleTeam.id,
        task_id: '5200',
        run_id: '6200',
        status: 'queued',
      },
    })),
    updateTeam: vi.fn<TeamsApi['updateTeam']>(async () => ({
      team: { ...sampleTeam, revision: 5, planned_member_limit: 12 },
    })),
    syncTeam: vi.fn<TeamsApi['syncTeam']>(),
    syncTeamsBulk: vi.fn<TeamsApi['syncTeamsBulk']>(),
    reverifyTeam: vi.fn<TeamsApi['reverifyTeam']>(),
    listMembers: vi.fn<TeamsApi['listMembers']>(),
    changeMemberRoles: vi.fn<TeamsApi['changeMemberRoles']>(),
    leaveMembers: vi.fn<TeamsApi['leaveMembers']>(),
    removeMembers: vi.fn<TeamsApi['removeMembers']>(),
    listInvitations: vi.fn<TeamsApi['listInvitations']>(),
    getInvitation: vi.fn<TeamsApi['getInvitation']>(),
    listCandidates: vi.fn<TeamsApi['listCandidates']>(),
    resolveCandidates: vi.fn<TeamsApi['resolveCandidates']>(),
    previewJoin: vi.fn<TeamsApi['previewJoin']>(),
    submitJoin: vi.fn<TeamsApi['submitJoin']>(),
    inviteExternal: vi.fn<TeamsApi['inviteExternal']>(),
    getJoinRequest: vi.fn<TeamsApi['getJoinRequest']>(),
    continueInvitation: vi.fn<TeamsApi['continueInvitation']>(),
    retryInvitation: vi.fn<TeamsApi['retryInvitation']>(),
    continueInvitationsBulk: vi.fn<TeamsApi['continueInvitationsBulk']>(),
    retryInvitationsBulk: vi.fn<TeamsApi['retryInvitationsBulk']>(),
    freezeAccountSelection: vi.fn<TeamsApi['freezeAccountSelection']>(),
  };
  return { ...base, ...overrides };
}

export const joinTeam: TeamDTO = {
  id: '9007199254740993',
  revision: 4,
  workspace_id: 'ws-alpha-01',
  name: 'Alpha Studio',
  display_name: 'Alpha 研发组',
  manager_account: { id: '1001', email: 'owner@example.test', archived: true },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 8,
  confirmed_member_count: 5,
  pending_invite_count: 1,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: '2026-11-27T14:00:00Z',
};
export function joinPreview(limitSet = true) {
  return {
    team_id: joinTeam.id,
    selection_id: null,
    selection_revision: null,
    snapshot_revision: '4',
    snapshot_at: '2026-11-27T15:00:00Z',
    team_last_synced_at: '2026-11-27T14:00:00Z',
    requires_sync: false,
    counts: {
      requested_count: 1,
      unique_count: 1,
      duplicate_count: 0,
      unavailable_count: 0,
      another_team_count: 0,
      already_member_count: 0,
      same_team_active_count: 0,
      missing_auth_count: 0,
      resume_invite_count: 0,
      new_count: 1,
      eligible_count: 1,
    },
    capacity: {
      basis: limitSet ? ('planned_member_limit' as const) : ('unavailable' as const),
      purchased_seats: null,
      planned_member_limit: limitSet ? 12 : null,
      effective_limit: limitSet ? 12 : null,
      occupied_count: 6,
      additional_required: 1,
      available_count: limitSet ? 6 : null,
      can_submit: limitSet,
      blocking_reason_code: limitSet ? null : ('team_limit_required' as const),
    },
  };
}
export function joinReceipt() {
  return {
    id: '9501',
    team_id: joinTeam.id,
    operation: 'join' as const,
    accepted: true as const,
    reused: false,
    status: 'preparing' as const,
    waiting_reason_code: null,
    selection_id: null,
    selection_revision: null,
    batch_id: '5701',
    task_id: '5901',
    run_id: '6901',
    created_at: '2026-11-27T15:00:00Z',
    items_url: `/api/teams/${joinTeam.id}/join-requests/9501`,
    capacity: joinPreview().capacity,
    counts: {
      requested_count: 1,
      unique_count: 1,
      duplicate_count: 0,
      pending_count: 1,
      accepted_count: 0,
      reused_count: 0,
      skipped_count: 0,
      failed_count: 0,
    },
  };
}
export function createJoinApi(overrides: Partial<TeamsApi> = {}): TeamsApi {
  const candidate = {
    account: { id: '3001', email: 'free-01@example.test', archived: false },
    category: 'new' as const,
    auth_capability: 'available' as const,
    has_access_token: true,
    has_password: true,
    totp_enabled: true,
    email_status: 'unmarked' as const,
    other_teams: [],
    disabled: false,
    reason_code: null,
  };
  return createStubTeamsApi({
    listCandidates: vi.fn(async () => ({
      items: [
        candidate,
        {
          ...candidate,
          account: { id: '3002', email: 'other-team@example.test', archived: false },
          category: 'another_team' as const,
          other_teams: [
            { id: '999', workspace_id: 'other-workspace', name: 'Other Team', display_name: null },
          ],
          disabled: true,
          reason_code: 'already_in_another_team',
        },
      ],
      total: 2,
      page: 1,
      page_size: 20,
      revision: 'candidates:1',
    })),
    resolveCandidates: vi.fn(async () => ({
      requested_count: 2,
      unique_count: 2,
      duplicate_count: 0,
      items: [
        {
          input: 'free-01@example.test',
          match_status: 'matched' as const,
          candidates: [candidate],
          reason_code: null,
        },
        {
          input: 'ghost@example.test',
          match_status: 'not_found' as const,
          candidates: [],
          reason_code: 'account_not_found',
        },
      ],
    })),
    previewJoin: vi.fn(async () => joinPreview()),
    submitJoin: vi.fn(async () => joinReceipt()),
    getJoinRequest: vi.fn(async () => ({
      request: joinReceipt(),
      total: 1,
      page: 1,
      page_size: 20,
      revision: 'request:1',
      items: [
        {
          ordinal: 0,
          account_id: '3001',
          invitation_id: null,
          acceptance_status: 'pending' as const,
          task_id: null,
          run_id: null,
          execution_status: 'none' as const,
          reason_code: null,
          message: null,
        },
      ],
    })),
    ...overrides,
  });
}

export function registerTeamModalTestHooks() {
  beforeEach(() => {
    polyfillDialog();
    vi.useFakeTimers();
    vi.stubGlobal('scrollTo', vi.fn());
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response(
            '{"ok":true,"items":[{"id":9007199254740999,"email":"manager@example.test","archived":true,"account_status":"active","team_memberships":[]}]}',
            { status: 200, headers: { 'Content-Type': 'application/json' } },
          ),
      ),
    );
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });
}
