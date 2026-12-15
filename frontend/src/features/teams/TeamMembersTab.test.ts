// @vitest-environment jsdom
import { mockTeamPhone, teamPhoneTools } from '../../../tests/support/teams/teamMobileTest';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import TeamMembersTab from './TeamMembersTab.vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamMemberDTO, TeamsHostCallbacks } from './contracts';

let wrapper: VueWrapper;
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
  wrapper?.unmount();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const team: TeamDTO = {
  id: '7',
  workspace_id: 'ws-roles',
  name: '角色测试',
  display_name: null,
  revision: 1,
  manager_account: { id: '71', email: 'owner@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 10,
  confirmed_member_count: 5,
  pending_invite_count: 0,
  processing_count: 0,
  last_synced_at: '2026-12-02T00:00:00Z',
  last_sync_status: 'success',
};
function member(id: string, overrides: Partial<TeamMemberDTO> = {}): TeamMemberDTO {
  return {
    id,
    team_id: '7',
    remote_user_id: `remote-${id}`,
    email: `member-${id}@example.test`,
    account: null,
    role: 'member',
    membership_state: 'joined',
    joined_at: null,
    last_verified_at: null,
    latest_task: null,
    ...overrides,
  };
}
function mountMembers(items: TeamMemberDTO[], total = items.length) {
  const listMembers = vi.fn<TeamsApi['listMembers']>(async (_id, query) => ({
    items: query.page === 2 ? [member('906')] : items,
    total,
    page: query.page || 1,
    page_size: query.page_size || 20,
    revision: 'roles:1',
  }));
  const receipt = {
    accepted: true as const,
    reused: false,
    team_id: '7',
    task_id: '4001',
    run_id: '5001',
    status: 'queued' as const,
  };
  const changeMemberRoles = vi.fn(async () => receipt);
  const callbacks: TeamsHostCallbacks = {
    notify: vi.fn(),
    formatDateTime: (value) => value || '—',
    openTask: vi.fn(),
    openTasksForTeam: vi.fn(),
    openAccountDetail: vi.fn(),
    openAccountsCandidateMode: vi.fn(),
    onNavigation: vi.fn(),
  };
  wrapper = mount(TeamMembersTab, {
    attachTo: document.body,
    props: {
      api: { listMembers, changeMemberRoles } as unknown as TeamsApi,
      teamId: '7',
      team,
      visible: true,
      callbacks,
    },
  });
  return { listMembers, changeMemberRoles, receipt, callbacks };
}

it('成员行通过正常入口调整角色并把受理任务交给详情追踪', async () => {
  const { changeMemberRoles, receipt } = mountMembers([member('9007199254740993')]);
  await flushPromises();
  const action = wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '调整角色');
  expect(action).toBeDefined();
  await action!.trigger('click');
  expect(wrapper.get('dialog[open]').text()).toContain('1 名成员');
  await wrapper.get('select[name="member-role-target"]').setValue('owner');
  await wrapper.get('form#teamMemberRolesForm').trigger('submit');
  await flushPromises();
  expect(changeMemberRoles).toHaveBeenCalledWith(
    '7',
    { member_ids: ['9007199254740993'], role: 'owner' },
    expect.any(AbortSignal),
  );
  expect(wrapper.emitted('role-change-accepted')).toEqual([[receipt]]);
});

it('批量仅选择当前页可调整成员，翻页后清空选择', async () => {
  mountMembers(
    [
      member('901'),
      member('902'),
      member('903', { membership_state: 'left' }),
      member('904', { membership_state: 'unconfirmed' }),
      member('905', { remote_user_id: null }),
    ],
    21,
  );
  await flushPromises();
  expect(wrapper.findAll('tbody input[type="checkbox"]:disabled')).toHaveLength(3);
  await wrapper.get('input[aria-label="全选当前页可调整角色的成员"]').setValue(true);
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('当前页已选 2 名成员');
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '批量调整角色')!
    .trigger('click');
  expect(wrapper.get('dialog[open]').text()).toContain('2 名成员');
  await wrapper.get('button[aria-label="关闭角色调整弹窗"]').trigger('click');
  await wrapper.get('button[aria-label="第 2 页"]').trigger('click');
  await flushPromises();
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
  expect(wrapper.get('tbody input[type="checkbox"]').element).toHaveProperty('checked', false);
});

it.each([1, 2])('成员在第 %s 页改条数只读取新条数首页，保留筛选并清除本页选择', async (firstPage) => {
  vi.useFakeTimers();
  const { listMembers } = mountMembers([member('901')], 60);
  await flushPromises();
  const search = wrapper.get('input[aria-label="搜索工作区成员"]');
  await search.setValue('member');
  await search.trigger('keydown', { key: 'Enter' });
  await flushPromises();
  const before = listMembers.mock.calls.length;
  if (firstPage === 2) {
    await wrapper.get('button[aria-label="第 2 页"]').trigger('click');
    await flushPromises();
  }
  await wrapper.get('tbody input[type="checkbox"]').setValue(true);
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('当前页已选 1 名成员');
  const size = wrapper.get('select[aria-label="每页条数"]');
  await size.setValue('50');
  await flushPromises();
  await size.trigger('change');
  await flushPromises();
  const filters = { q: 'member', membership_state: 'joined', linked: 'all', include_facets: '1' };
  expect(listMembers.mock.calls.slice(before).map(([teamId, query]) => [teamId, query])).toEqual([
    ...(firstPage === 2 ? [['7', { ...filters, page: 2, page_size: 20 }]] : []),
    ['7', { ...filters, page: 1, page_size: 50 }],
  ]);
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
});

it('批量角色调整仅提交当前页勾选的成员记录', async () => {
  const { changeMemberRoles, receipt } = mountMembers([member('901'), member('902'), member('903')]);
  await flushPromises();
  await wrapper.get('input[aria-label="选择成员 member-901@example.test"]').setValue(true);
  await wrapper.get('input[aria-label="选择成员 member-903@example.test"]').setValue(true);
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '批量调整角色')!
    .trigger('click');
  await wrapper.get('select[name="member-role-target"]').setValue('admin');
  expect(wrapper.get('button[type="submit"][form="teamMemberRolesForm"]').text()).toContain(
    '2 名成员设为管理员',
  );
  await wrapper.get('#teamMemberRolesForm').trigger('submit');
  await flushPromises();
  expect(changeMemberRoles).toHaveBeenCalledWith(
    '7',
    { member_ids: ['901', '903'], role: 'admin' },
    expect.any(AbortSignal),
  );
  expect(wrapper.emitted('role-change-accepted')).toEqual([[receipt]]);
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
});

it('现任管理母号降级选项解释需要先更换母号', async () => {
  mountMembers([member('901', { account: team.manager_account, role: 'owner' })]);
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '调整角色')!
    .trigger('click');
  expect(wrapper.get('option[value="admin"]').element).toHaveProperty('disabled', true);
  expect(wrapper.get('option[value="member"]').element).toHaveProperty('disabled', true);
  expect(wrapper.get('dialog[open]').text()).toContain('先更换管理母号');
});

it('切换团队时关闭旧成员角色弹窗，避免向新团队提交旧成员', async () => {
  mountMembers([member('901')]);
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '调整角色')!
    .trigger('click');
  expect(wrapper.find('dialog[open]').exists()).toBe(true);
  await wrapper.setProps({ teamId: '8', team: { ...team, id: '8' } });
  await flushPromises();
  expect(wrapper.find('dialog[open]').exists()).toBe(false);
});

it('未关联本地账号的成员明确标记外部账号且不提供本地账号入口', async () => {
  const listMembers = vi.fn<TeamsApi['listMembers']>(async () => ({
    items: [
      {
        id: '901',
        team_id: '7',
        remote_user_id: 'remote-friend',
        email: 'friend@example.test',
        account: null,
        role: 'member',
        membership_state: 'joined',
        joined_at: null,
        last_verified_at: null,
        updated_at: '2026-11-28T00:00:00Z',
        latest_task: null,
      },
    ],
    total: 1,
    page: 1,
    page_size: 20,
    revision: 'members:external',
  }));
  const callbacks: TeamsHostCallbacks = {
    notify: vi.fn(),
    formatDateTime: (value) => value || '—',
    openTask: vi.fn(),
    openTasksForTeam: vi.fn(),
    openAccountDetail: vi.fn(),
    openAccountsCandidateMode: vi.fn(),
    onNavigation: vi.fn(),
  };
  wrapper = mount(TeamMembersTab, {
    props: { api: { listMembers } as unknown as TeamsApi, teamId: '7', visible: true, callbacks },
  });
  await flushPromises();
  const row = wrapper.get('tbody tr');
  expect(row.text()).toContain('外部账号');
  expect(row.text()).toContain('非本系统管理');
  expect(row.findAll('button').map((button) => button.text())).not.toContain('查看本地账号');
});

it('手机成员全选仅覆盖可调整角色的成员，三个筛选沿用同一查询', async () => {
  mockTeamPhone();
  const { listMembers, changeMemberRoles } = mountMembers([
    member('901'),
    member('902'),
    member('903', { membership_state: 'left' }),
    member('904', { remote_user_id: null }),
  ]);
  await flushPromises();
  const { selection, open } = teamPhoneTools(wrapper, '全选当前页可调整角色的成员', [
    '本地账号',
    '角色',
    '成员状态',
  ]);
  await wrapper.get('tbody input[type=checkbox]').setValue(true);
  expect(selection.element.indeterminate).toBe(true);
  await selection.setValue(true);
  expect(wrapper.findAll('tbody input:checked')).toHaveLength(2);
  expect(wrapper.findAll('tbody input:checked:disabled')).toHaveLength(0);
  for (const [field, name, value] of [
    ['本地账号', 'member-linked', 'unlinked'],
    ['角色', 'member-role', 'admin'],
    ['成员状态', 'member-state', 'left'],
  ]) {
    const sheet = await open(field);
    await sheet.get(`input[name="${name}"][value="${value}"]`).setValue(true);
    await flushPromises();
    expect(document.querySelector('dialog[open]')).toBeNull();
    expect(selection.element.checked).toBe(false);
  }
  expect(listMembers).toHaveBeenCalledTimes(4);
  expect(listMembers.mock.lastCall?.[1]).toMatchObject({
    page: 1,
    linked: 'unlinked',
    role: 'admin',
    membership_state: 'left',
  });
  expect(changeMemberRoles).not.toHaveBeenCalled();
  listMembers.mockReturnValueOnce(new Promise(() => {}));
  await wrapper.get('.ui-refresh-button').trigger('click');
  expect(selection.element.disabled).toBe(true);
});

it('手机成员没有可调整角色的记录时仍可筛选，禁用全选', async () => {
  mockTeamPhone();
  mountMembers([member('901', { remote_user_id: null })]);
  await flushPromises();
  const { selection } = teamPhoneTools(wrapper, '全选当前页可调整角色的成员', [
    '本地账号',
    '角色',
    '成员状态',
  ]);
  expect(selection.element.disabled).toBe(true);
});
