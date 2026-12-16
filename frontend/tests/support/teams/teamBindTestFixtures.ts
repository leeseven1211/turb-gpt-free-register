import { afterEach, beforeEach, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import TeamBindModal from '../../../src/features/teams/TeamBindModal.vue';
import type { TeamsApi } from '../../../src/api/teams';
import type { TeamDTO } from '../../../src/features/teams/contracts';

export const managerId = '9007199254740993';

export const nextManagerId = '9007199254740995';

export const team = {
  id: '9007199254740997',
  revision: 4,
  workspace_id: 'workspace-fixed',
  name: '远端团队',
  display_name: '本地团队',
  role: 'owner',
  manager_account: { id: managerId, email: 'first@example.test', archived: true },
  purchased_seats: null,
  planned_member_limit: 5,
  confirmed_member_count: null,
  pending_invite_count: null,
  processing_count: 0,
  last_synced_at: null,
  last_sync_status: 'never',
} as unknown as TeamDTO;

export function workspace(id = 'workspace-fixed') {
  return {
    workspace_id: id,
    workspace_type: 'team',
    name: `团队 ${id}`,
    role: 'admin',
    can_manage: true,
    purchased_seats: null,
    capabilities: { read_members: true, read_invitations: true, invite_members: null },
  };
}

export function apiFor(accountId = managerId, options: Record<string, unknown> = {}) {
  return {
    list: vi.fn<TeamsApi['list']>(async () => ({
      items: [],
      total: 0,
      page: 1,
      page_size: 100,
      revision: 'teams:empty',
    })),
    createBindingProbe: vi.fn(async () => ({
      probe_id: '31',
      status: 'queued',
      task_id: '41',
      run_id: '51',
    })),
    getBindingProbe: vi.fn(async () => ({
      id: '31',
      revision: 7,
      manager_account: {
        id: accountId,
        email: accountId === managerId ? 'first@example.test' : 'second@example.test',
        archived: false,
      },
      status: 'success',
      stage: 'complete',
      task_id: '41',
      run_id: '51',
      workspaces: [workspace()],
      suggested_workspace_id: 'workspace-fixed',
      completed_at: '2026-11-27T08:00:00Z',
      expires_at: '2099-01-01T00:00:00Z',
      error_info: null,
      ...options,
    })),
    createTeam: vi.fn(async () => ({ team })),
    updateTeam: vi.fn(async () => ({ team })),
  } as unknown as TeamsApi;
}

export const mounted: VueWrapper[] = [];

export function bind(api: TeamsApi, mode: 'bind' | 'change_manager' = 'bind') {
  const wrapper = mount(TeamBindModal, {
    attachTo: document.body,
    props: { api, mode, team: mode === 'change_manager' ? team : undefined, open: true, visible: true },
  });
  mounted.push(wrapper);
  return wrapper;
}

export function submitButton(wrapper: VueWrapper, text = '确认绑定工作区') {
  return wrapper.findAll('button').find((button) => button.text().includes(text))!;
}

export async function probeAccount(wrapper: VueWrapper, index = 0) {
  await flushPromises();
  await wrapper.findAll('.tm-candidate-row')[index]!.find('button').trigger('click');
  await flushPromises();
}

export function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (cause: unknown) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}

export function boundReceipt(): Awaited<ReturnType<TeamsApi['createTeam']>> {
  return {
    team,
    sync: { accepted: true, reused: false, team_id: team.id, task_id: '61', run_id: '71', status: 'queued' },
  };
}

export type TeamPage = Awaited<ReturnType<TeamsApi['list']>>;

export function managerTeamPage(items: TeamDTO[], page = 1, total = items.length): TeamPage {
  return { items, total, page, page_size: 100, revision: `teams:${page}` };
}

export function registerTeamBindTestHooks(): void {
  beforeEach(() => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: true,
        status: 200,
        redirected: false,
        text: async () =>
          JSON.stringify({
            items: [
              { id: managerId, email: 'first@example.test', archived: true, team_memberships: [] },
              { id: nextManagerId, email: 'second@example.test', archived: false, team_memberships: [] },
            ],
          }),
      })),
    );
    vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    HTMLDialogElement.prototype.showModal = function () {
      this.setAttribute('open', '');
    };
    HTMLDialogElement.prototype.close = function () {
      this.removeAttribute('open');
    };
  });

  afterEach(() => {
    for (const wrapper of mounted.splice(0)) wrapper.unmount();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });
}
