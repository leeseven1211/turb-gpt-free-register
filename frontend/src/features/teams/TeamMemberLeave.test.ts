// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamMemberDTO, TeamSyncActionResponse, TeamsHostCallbacks } from './contracts';
import TeamMembersTab from './TeamMembersTab.vue';
import TeamMemberRolesModal from './TeamMemberRolesModal.vue';

const team: TeamDTO = {
  id: '7',
  workspace_id: 'ws-leave',
  name: '成员退出测试',
  display_name: null,
  revision: 1,
  manager_account: { id: '71', email: 'manager@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 10,
  confirmed_member_count: 4,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'failed',
  last_synced_at: '2026-12-02T00:00:00Z',
  availability: {
    status: 'deactivated',
    reason_code: 'team_workspace_deactivated',
    message: '工作区已停用',
    checked_at: '2026-12-02T01:00:00Z',
    checked_by_account_id: '71',
  },
};
const receipt: TeamSyncActionResponse = {
  accepted: true,
  reused: false,
  team_id: '7',
  task_id: '4001',
  run_id: '5001',
  status: 'queued',
};
function member(id: string, overrides: Partial<TeamMemberDTO> = {}): TeamMemberDTO {
  return {
    id,
    team_id: '7',
    remote_user_id: `remote-${id}`,
    email: `member-${id}@example.test`,
    account: { id: `1${id}`, email: `member-${id}@example.test`, archived: false },
    role: 'member',
    membership_state: 'joined',
    joined_at: null,
    last_verified_at: null,
    latest_task: null,
    ...overrides,
  };
}
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
const mounted: VueWrapper[] = [];
beforeEach(() => {
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '');
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open');
  };
});
afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.restoreAllMocks();
});
function mountMembers(
  items: TeamMemberDTO[],
  leaveMembers = vi.fn<TeamsApi['leaveMembers']>(async () => receipt),
) {
  const callbacks: TeamsHostCallbacks = {
    notify: vi.fn(),
    formatDateTime: (value) => value || '—',
    openTask: vi.fn(),
    openTasksForTeam: vi.fn(),
    openAccountDetail: vi.fn(),
    openAccountsCandidateMode: vi.fn(),
    onNavigation: vi.fn(),
  };
  const listMembers = vi.fn<TeamsApi['listMembers']>(async () => ({
    items,
    total: items.length,
    page: 1,
    page_size: 20,
    revision: 'leave:1',
  }));
  const wrapper = mount(TeamMembersTab, {
    attachTo: document.body,
    props: {
      api: { listMembers, leaveMembers } as unknown as TeamsApi,
      teamId: '7',
      team,
      visible: true,
      callbacks,
    },
  });
  mounted.push(wrapper);
  return { wrapper, leaveMembers, callbacks };
}

it('停用工作区中的关联所有者可确认退出，提交前说明访问权限影响', async () => {
  const { wrapper, leaveMembers } = mountMembers([member('9007199254740993', { role: 'owner' })]);
  await flushPromises();
  const action = wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '退出工作区');
  expect(action).toBeDefined();
  expect(action!.element).toHaveProperty('disabled', false);
  await action!.trigger('click');
  expect(leaveMembers).not.toHaveBeenCalled();
  expect(wrapper.get('dialog[open]').text()).toContain('失去该工作区的访问权限');
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  await flushPromises();
  expect(leaveMembers).toHaveBeenCalledWith(
    '7',
    { member_ids: ['9007199254740993'] },
    expect.any(AbortSignal),
  );
  expect(wrapper.emitted('member-leave-accepted')).toEqual([[receipt]]);
});

it('批量保留全部勾选，含外部账号时明确可退出人数并阻止整批提交', async () => {
  const { wrapper, leaveMembers } = mountMembers([member('901'), member('902', { account: null })]);
  await flushPromises();
  await wrapper.get('input[aria-label="全选当前页可调整角色的成员"]').setValue(true);
  const action = wrapper.findAll('button').find((button) => button.text() === '批量退出工作区');
  expect(action).toBeDefined();
  await action!.trigger('click');
  const dialog = wrapper.get('dialog[open]');
  expect(dialog.text()).toContain('已选 2 名成员，可退出 1 名，无法退出 1 名');
  expect(dialog.text()).toContain('member-901@example.test');
  expect(dialog.text()).toContain('member-902@example.test');
  expect(dialog.text()).toContain('外部账号未关联本地账号');
  expect(wrapper.get('button[type="submit"][form="teamMemberLeaveForm"]').element).toHaveProperty(
    'disabled',
    true,
  );
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  expect(leaveMembers).not.toHaveBeenCalled();
});

it('批量退出发送明确勾选名单，提交中阻止重复发送', async () => {
  const pending = deferred<TeamSyncActionResponse>();
  const leaveMembers = vi.fn<TeamsApi['leaveMembers']>(() => pending.promise);
  const { wrapper } = mountMembers([member('901'), member('902'), member('903')], leaveMembers);
  await flushPromises();
  await wrapper.get('input[aria-label="选择成员 member-901@example.test"]').setValue(true);
  await wrapper.get('input[aria-label="选择成员 member-903@example.test"]').setValue(true);
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '批量退出工作区')!
    .trigger('click');
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  expect(wrapper.get('button[type="submit"][form="teamMemberLeaveForm"]').element).toHaveProperty(
    'disabled',
    true,
  );
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  expect(leaveMembers).toHaveBeenCalledTimes(1);
  expect(leaveMembers).toHaveBeenCalledWith('7', { member_ids: ['901', '903'] }, expect.any(AbortSignal));
  pending.resolve(receipt);
  await flushPromises();
  expect(wrapper.emitted('member-leave-accepted')).toEqual([[receipt]]);
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
});

it('母号、外部账号和缺少远端身份的成员展示不可退出原因，已退出记录仍可看任务', async () => {
  const { wrapper, callbacks } = mountMembers([
    member('901', { account: team.manager_account, role: 'owner' }),
    member('902', { account: null }),
    member('903', { remote_user_id: null }),
    member('904', {
      membership_state: 'left',
      latest_task: { task_id: '4002', run_id: '5002', status: 'failed' },
    }),
  ]);
  await flushPromises();
  const rows = wrapper.findAll('tbody tr');
  for (const row of rows) {
    expect(row.findAll('button').find((button) => button.text() === '退出工作区')?.element).toHaveProperty(
      'disabled',
      true,
    );
  }
  expect(rows[0]!.text()).toContain('先更换管理母号');
  expect(rows[1]!.text()).toContain('外部账号未关联本地账号');
  expect(rows[2]!.text()).toContain('先同步核验');
  await rows[3]!
    .findAll('button')
    .find((button) => button.text() === '查看任务')!
    .trigger('click');
  expect(callbacks.openTask).toHaveBeenCalledWith('4002', '5002');
  expect(rows[3]!.get('input[type="checkbox"]').element).toHaveProperty('disabled', true);
});

it('远端拒绝最后一位所有者退出时保留具体原因并允许查看后重试', async () => {
  const leaveMembers = vi.fn<TeamsApi['leaveMembers']>(async () => {
    throw new TeamApiError('这是工作区最后一位所有者，请先设置其他所有者', 422, {
      code: 'team_last_owner_required',
    });
  });
  const { wrapper } = mountMembers([member('901', { role: 'owner' })], leaveMembers);
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '退出工作区')!
    .trigger('click');
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain('最后一位所有者');
  expect(wrapper.get('button[type="submit"][form="teamMemberLeaveForm"]').element).toHaveProperty(
    'disabled',
    false,
  );
});

it('关闭退出确认后旧受理回包不影响新会话', async () => {
  const pending = deferred<TeamSyncActionResponse>();
  const leaveMembers = vi.fn<TeamsApi['leaveMembers']>(() => pending.promise);
  const wrapper = mount(TeamMemberRolesModal, {
    attachTo: document.body,
    props: {
      api: { leaveMembers } as unknown as TeamsApi,
      teamId: '7',
      managerAccountId: '71',
      members: [member('901')],
      open: true,
      visible: true,
      action: 'leave',
    },
  });
  mounted.push(wrapper);
  await flushPromises();
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  await wrapper.setProps({ open: false });
  pending.resolve(receipt);
  await flushPromises();
  expect(wrapper.emitted('accepted')).toBeUndefined();
});
