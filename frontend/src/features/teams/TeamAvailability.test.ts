// @vitest-environment jsdom
import { afterEach, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamsHostCallbacks } from './contracts';
import TeamDetailView from './TeamDetailView.vue';
import TeamsListView from './TeamsListView.vue';

const team: TeamDTO = {
  id: '7',
  revision: 3,
  workspace_id: 'workspace-availability',
  name: '状态核验团队',
  display_name: null,
  manager_account: { id: '31', email: 'manager@example.test', archived: false },
  role: 'owner',
  purchased_seats: 5,
  planned_member_limit: null,
  confirmed_member_count: 5,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'failed',
  last_synced_at: '2026-12-01T08:00:00Z',
};
const deactivatedTeam = Object.assign({}, team, {
  availability: {
    status: 'deactivated' as const,
    reason_code: 'team_workspace_deactivated',
    message: '远端已停用此工作区',
    checked_at: '2026-12-02T01:00:00Z',
    checked_by_account_id: '31',
  },
  last_sync_error: {
    code: 'team_workspace_deactivated',
    message: '工作区已停用，无法拉取最新成员',
    stage: 'members',
    retryable: false,
  },
  latest_sync_task: { task_id: '901', run_id: '902', status: 'failed' },
});
const mounted: VueWrapper[] = [];
afterEach(() => {
  for (const wrapper of mounted.splice(0)) wrapper.unmount();
  vi.restoreAllMocks();
});
function callbacks(): TeamsHostCallbacks {
  return {
    notify: vi.fn(),
    formatDateTime: (value) => value || '—',
    openTask: vi.fn(),
    openTasksForTeam: vi.fn(),
    openAccountDetail: vi.fn(),
    openAccountsCandidateMode: vi.fn(),
    onNavigation: vi.fn(),
  };
}
async function mountList(value: TeamDTO) {
  const host = callbacks();
  const list = vi.fn<TeamsApi['list']>().mockResolvedValue({
    items: [value],
    total: 1,
    page: 1,
    page_size: 20,
    revision: 'teams:1',
  });
  const wrapper = mount(TeamsListView, {
    props: { api: { list } as unknown as TeamsApi, visible: true, callbacks: host },
  });
  mounted.push(wrapper);
  await flushPromises();
  return { wrapper, host };
}

it('列表名称附近展示工作区停用与具体失败原因，并打开最近同步任务', async () => {
  const { wrapper, host } = await mountList(deactivatedTeam);
  const identity = wrapper.get('.tm-workspace-copy');
  expect(identity.text()).toContain('工作区已停用');
  expect(identity.text()).toContain('工作区已停用，无法拉取最新成员');
  await identity.get('button[aria-label="查看最近同步任务 #901"]').trigger('click');
  expect(host.openTask).toHaveBeenCalledWith('901', '902');
});

it('详情展示真实原因与核验时间，失败名单标明历史快照并提供任务入口', async () => {
  const host = callbacks();
  const detail = vi.fn<TeamsApi['detail']>().mockResolvedValue({
    team: deactivatedTeam,
    permission_verified_at: null,
    actions: {
      sync: { enabled: true, reason_code: null },
      reverify: { enabled: true, reason_code: null },
      join: { enabled: false, reason_code: 'team_workspace_unavailable' },
    },
  });
  const wrapper = mount(TeamDetailView, {
    props: {
      api: { detail } as unknown as TeamsApi,
      teamId: '7',
      section: 'members',
      visible: true,
      callbacks: host,
    },
    global: { stubs: { TeamMembersTab: true, TeamInvitationsTab: true } },
  });
  mounted.push(wrapper);
  await flushPromises();
  expect(wrapper.get('[aria-label="工作区详情摘要"]').text()).toContain('工作区已停用');
  expect(wrapper.get('[aria-label="工作区详情摘要"]').text()).toContain('2026-12-02T01:00:00Z');
  expect(wrapper.text()).toContain('远端已停用此工作区');
  const banner = wrapper.get('[role="alert"]');
  expect(banner.text()).toContain('工作区已停用，无法拉取最新成员');
  expect(banner.text()).toContain('历史成员快照');
  expect(banner.text()).toContain('2026-12-01T08:00:00Z');
  await banner.get('button[aria-label="查看最近同步任务 #901"]').trigger('click');
  expect(host.openTask).toHaveBeenCalledWith('901', '902');
});

it('网络错误与旧 DTO 缺字段保留待核验，不把未知成员视为已删除', async () => {
  const unknown = Object.assign({}, team, {
    availability: {
      status: 'unknown' as const,
      reason_code: 'network_timeout',
      message: '网络异常，工作区状态待核验',
      checked_at: null,
      checked_by_account_id: null,
    },
    last_sync_error: {
      code: 'network_timeout',
      message: '连接超时，成员状态待核验',
      stage: 'members',
      retryable: true,
    },
  });
  const { wrapper } = await mountList(unknown);
  expect(wrapper.get('.tm-workspace-copy').text()).toContain('可用性待核验');
  expect(wrapper.text()).toContain('连接超时，成员状态待核验');
  expect(wrapper.text()).not.toContain('已删除');
  const { wrapper: legacy } = await mountList(team);
  expect(legacy.get('.tm-workspace-copy').text()).toContain('可用性待核验');
  expect(legacy.text()).not.toContain('已删除');
});
