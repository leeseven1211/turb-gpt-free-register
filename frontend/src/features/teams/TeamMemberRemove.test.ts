// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamMemberDTO, TeamSyncActionResponse, TeamsHostCallbacks } from './contracts';
import TeamMembersTab from './TeamMembersTab.vue';
import TeamMemberRemoveModal from './TeamMemberRemoveModal.vue';

const team: TeamDTO = {
  id: '7',
  workspace_id: 'ws-remove',
  name: '成员移出测试',
  display_name: null,
  revision: 1,
  manager_account: { id: '71', email: 'manager@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 10,
  confirmed_member_count: 4,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: '2026-12-14T00:00:00Z',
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
  removeMembers = vi.fn<TeamsApi['removeMembers']>(async () => receipt),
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
    revision: 'remove:1',
  }));
  const wrapper = mount(TeamMembersTab, {
    attachTo: document.body,
    props: {
      api: { listMembers, removeMembers } as unknown as TeamsApi,
      teamId: '7',
      team,
      visible: true,
      callbacks,
    },
  });
  mounted.push(wrapper);
  return { wrapper, removeMembers, callbacks };
}

it('停用成员和外部成员均可由母号移出，确认前说明执行身份与访问影响', async () => {
  const stopped = member('901', {
    account: {
      id: '1901',
      email: 'member-901@example.test',
      archived: true,
      account_status: 'deactivated',
    } as TeamMemberDTO['account'],
  });
  const { wrapper, removeMembers } = mountMembers([stopped, member('902', { account: null })]);
  await flushPromises();
  const rows = wrapper.findAll('tbody tr');
  for (const row of rows) {
    expect(row.findAll('button').find((button) => button.text() === '移出成员')!.element).toHaveProperty(
      'disabled',
      false,
    );
  }
  expect(rows[0]!.findAll('button').some((button) => button.text() === '退出工作区')).toBe(true);
  await rows[0]!
    .findAll('button')
    .find((button) => button.text() === '移出成员')!
    .trigger('click');
  expect(removeMembers).not.toHaveBeenCalled();
  const dialog = wrapper.get('dialog[open]');
  expect(dialog.text()).toContain('管理母号会将所选成员移出');
  expect(dialog.text()).toContain('无需成员登录凭据');
  expect(dialog.text()).toContain('已停用的账号');
  expect(dialog.text()).toContain('失去该工作区的访问权限');
  await wrapper.get('#teamMemberRemoveForm').trigger('submit');
  await flushPromises();
  expect(removeMembers).toHaveBeenCalledWith('7', { member_ids: ['901'] }, expect.any(AbortSignal));
  expect(wrapper.emitted('member-remove-accepted')).toEqual([[receipt]]);
});

it('当前母号、缺少远端身份和非已加入成员不能移出', async () => {
  const { wrapper, removeMembers } = mountMembers([
    member('901', { account: team.manager_account, role: 'owner' }),
    member('902', { remote_user_id: null }),
    member('903', { membership_state: 'unconfirmed' }),
    member('904', { membership_state: 'left' }),
    member('905', { account: null, email: team.manager_account.email }),
  ]);
  await flushPromises();
  const actions = wrapper
    .findAll('tbody tr')
    .map((row) => row.findAll('button').find((button) => button.text() === '移出成员')!);
  actions.forEach((action) => expect(action.element).toHaveProperty('disabled', true));
  expect(actions[0]!.attributes('title')).toContain('先更换管理母号');
  expect(actions[1]!.attributes('title')).toContain('缺少远端用户标识');
  expect(removeMembers).not.toHaveBeenCalled();
});

it('批量移出保留精确勾选名单，提交中不重复发送', async () => {
  const pending = deferred<TeamSyncActionResponse>();
  const removeMembers = vi.fn<TeamsApi['removeMembers']>(() => pending.promise);
  const { wrapper } = mountMembers(
    [member('901'), member('902', { account: null }), member('903')],
    removeMembers,
  );
  await flushPromises();
  await wrapper.get('input[aria-label="选择成员 member-901@example.test"]').setValue(true);
  await wrapper.get('input[aria-label="选择成员 member-902@example.test"]').setValue(true);
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '批量移出成员')!
    .trigger('click');
  expect(wrapper.get('dialog[open]').text()).toContain('已选 2 名成员，可移出 2 名');
  await wrapper.get('#teamMemberRemoveForm').trigger('submit');
  await wrapper.get('#teamMemberRemoveForm').trigger('submit');
  expect(removeMembers).toHaveBeenCalledTimes(1);
  expect(removeMembers).toHaveBeenCalledWith('7', { member_ids: ['901', '902'] }, expect.any(AbortSignal));
  expect(wrapper.get('button[form="teamMemberRemoveForm"]').element).toHaveProperty('disabled', true);
  pending.resolve(receipt);
  await flushPromises();
  expect(wrapper.emitted('member-remove-accepted')).toEqual([[receipt]]);
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
});

it('含当前母号的批量确认保留所有目标并阻止整批提交', async () => {
  const { wrapper, removeMembers } = mountMembers([
    member('901', { account: team.manager_account, role: 'owner' }),
    member('902', { account: null }),
  ]);
  await flushPromises();
  await wrapper.get('input[aria-label="全选当前页可调整角色的成员"]').setValue(true);
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '批量移出成员')!
    .trigger('click');
  expect(wrapper.get('dialog[open]').text()).toContain('已选 2 名成员，可移出 1 名，无法移出 1 名');
  expect(wrapper.get('button[form="teamMemberRemoveForm"]').element).toHaveProperty('disabled', true);
  await wrapper.get('#teamMemberRemoveForm').trigger('submit');
  expect(removeMembers).not.toHaveBeenCalled();
});

it('后端权限拒绝留在确认框中显示具体原因', async () => {
  const { wrapper } = mountMembers(
    [member('901')],
    vi.fn(async () => {
      throw new TeamApiError('管理母号权限不足，请重新核验', 403, { code: 'team_permission_denied' });
    }),
  );
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '移出成员')!
    .trigger('click');
  await wrapper.get('#teamMemberRemoveForm').trigger('submit');
  await flushPromises();
  expect(wrapper.get('dialog[open] [role="alert"]').text()).toContain('管理母号权限不足');
  expect(wrapper.get('button[form="teamMemberRemoveForm"]').element).toHaveProperty('disabled', false);
});

for (const change of [{ visible: false }, { teamId: '8' }, { open: false }]) {
  it(`确认会话变化 ${JSON.stringify(change)} 后旧回包不再产生受理事件`, async () => {
    const pending = deferred<TeamSyncActionResponse>();
    const removeMembers = vi.fn<TeamsApi['removeMembers']>(() => pending.promise);
    const wrapper = mount(TeamMemberRemoveModal, {
      attachTo: document.body,
      props: {
        api: { removeMembers } as unknown as TeamsApi,
        teamId: '7',
        managerAccountId: '71',
        managerRole: 'owner',
        members: [member('901')],
        open: true,
        visible: true,
      },
    });
    mounted.push(wrapper);
    await flushPromises();
    await wrapper.get('#teamMemberRemoveForm').trigger('submit');
    await wrapper.setProps(change);
    expect(removeMembers.mock.calls[0]?.[2]?.aborted).toBe(true);
    pending.resolve(receipt);
    await flushPromises();
    expect(wrapper.emitted('accepted')).toBeUndefined();
  });
}
