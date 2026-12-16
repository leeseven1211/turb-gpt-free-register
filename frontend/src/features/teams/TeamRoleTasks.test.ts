// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { tasksApi, type OperationDetail } from '../../api/tasks';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamMemberDTO, TeamsHostCallbacks } from './contracts';
import TeamDetailView from './TeamDetailView.vue';

const team: TeamDTO = {
  id: '7',
  workspace_id: 'ws-role-task',
  name: '角色跟踪',
  display_name: null,
  revision: 1,
  manager_account: { id: '71', email: 'owner@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 10,
  confirmed_member_count: 1,
  pending_invite_count: 0,
  processing_count: 0,
  last_synced_at: '2026-12-02T00:00:00Z',
  last_sync_status: 'success',
};
const member: TeamMemberDTO = {
  id: '901',
  team_id: '7',
  remote_user_id: 'remote-901',
  email: 'member@example.test',
  account: null,
  role: 'member',
  membership_state: 'joined',
  joined_at: null,
  last_verified_at: null,
  latest_task: null,
};
const receipt = {
  accepted: true as const,
  reused: false,
  team_id: '7',
  task_id: '4001',
  run_id: '5001',
  status: 'queued' as const,
};
const callbacks: TeamsHostCallbacks = {
  notify: vi.fn(),
  formatDateTime: (value) => value || '—',
  openTask: vi.fn(),
  openTasksForTeam: vi.fn(),
  openAccountDetail: vi.fn(),
  openAccountsCandidateMode: vi.fn(),
  onNavigation: vi.fn(),
};
let wrapper: VueWrapper;
let completed = false;
beforeEach(() => {
  completed = false;
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '');
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open');
  };
  vi.spyOn(tasksApi, 'detail').mockImplementation(
    async () =>
      ({
        ok: true,
        task: {
          id: '4001',
          status: completed ? 'success' : 'running',
          runs: [{ id: '5001', status: completed ? 'success' : 'running' }],
        },
      }) as OperationDetail,
  );
});
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
  vi.restoreAllMocks();
});
function mountDetail(options: { leaving?: boolean; removing?: boolean } = {}) {
  const detail = vi.fn<TeamsApi['detail']>(async () => ({
    team,
    permission_verified_at: null,
    actions: {
      sync: { enabled: true, reason_code: null },
      reverify: { enabled: true, reason_code: null },
      join: { enabled: true, reason_code: null },
    },
  }));
  const listMembers = vi.fn<TeamsApi['listMembers']>(async () => ({
    items:
      (options.leaving || options.removing) && completed
        ? []
        : [
            {
              ...member,
              account: options.leaving ? { id: '1901', email: member.email, archived: false } : null,
              role: completed ? 'admin' : 'member',
            },
          ],
    total: (options.leaving || options.removing) && completed ? 0 : 1,
    page: 1,
    page_size: 20,
    revision: 'members:1',
  }));
  wrapper = mount(TeamDetailView, {
    attachTo: document.body,
    props: {
      api: {
        detail,
        listMembers,
        changeMemberRoles: vi.fn(async () => receipt),
        leaveMembers: vi.fn(async () => receipt),
        removeMembers: vi.fn(async () => receipt),
        syncTeam: vi.fn(async () => receipt),
      } as unknown as TeamsApi,
      teamId: '7',
      section: 'members',
      visible: true,
      callbacks,
    },
  });
  return { detail, listMembers };
}

it('母号移出外部成员后持续跟踪指定任务并在终态重读成员和详情', async () => {
  const { detail, listMembers } = mountDetail({ removing: true });
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '移出成员')!
    .trigger('click');
  await wrapper.get('#teamMemberRemoveForm').trigger('submit');
  await flushPromises();
  expect(wrapper.get('[aria-label="本页提交的工作区任务"]').text()).toContain('移出成员');
  completed = true;
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(tasksApi.detail).toHaveBeenCalledWith('4001', expect.any(AbortSignal));
  expect(detail.mock.calls.length).toBeGreaterThan(1);
  expect(listMembers.mock.calls.length).toBeGreaterThan(1);
  expect(wrapper.find('tbody tr td[data-label="成员"]').exists()).toBe(false);
});

it('角色任务在工作区无处理中计数时持续跟踪，终态后自动刷新详情和成员', async () => {
  const { detail, listMembers } = mountDetail();
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '调整角色')!
    .trigger('click');
  await wrapper.get('select[name="member-role-target"]').setValue('admin');
  await wrapper.get('#teamMemberRolesForm').trigger('submit');
  await flushPromises();
  expect(wrapper.find('[aria-label="本页提交的工作区任务"]').exists()).toBe(true);
  completed = true;
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(tasksApi.detail).toHaveBeenCalledWith('4001', expect.any(AbortSignal));
  expect(detail.mock.calls.length).toBeGreaterThan(1);
  expect(listMembers.mock.calls.length).toBeGreaterThan(1);
  expect(wrapper.get('tbody tr td[data-label="角色"]').text()).toBe('管理员');
  const count = vi.mocked(tasksApi.detail).mock.calls.length;
  await vi.advanceTimersByTimeAsync(6000);
  expect(tasksApi.detail).toHaveBeenCalledTimes(count);
});

it('重试同步通过受理回执继续刷新，详情尚未投影同步排队也能追踪', async () => {
  const { listMembers } = mountDetail();
  await flushPromises();
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '同步')!
    .trigger('click');
  await flushPromises();
  completed = true;
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(tasksApi.detail).toHaveBeenCalledWith('4001', expect.any(AbortSignal));
  expect(listMembers.mock.calls.length).toBeGreaterThan(1);
  expect(wrapper.get('tbody tr td[data-label="角色"]').text()).toBe('管理员');
});

it('其他任务运行时自动刷新保留当前页勾选，允许准备下一批角色调整', async () => {
  mountDetail();
  await flushPromises();
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '同步')!
    .trigger('click');
  await flushPromises();
  await wrapper.get('input[aria-label="选择成员 member@example.test"]').setValue(true);
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(wrapper.get('input[aria-label="选择成员 member@example.test"]').element).toHaveProperty(
    'checked',
    true,
  );
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('当前页已选 1 名成员');
});

it('角色任务终态后的详情读取失败会继续刷新，成功后才停止', async () => {
  const { detail } = mountDetail();
  await flushPromises();
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '同步')!
    .trigger('click');
  await flushPromises();
  completed = true;
  detail.mockRejectedValueOnce(new Error('详情网络临时失败'));
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  const count = detail.mock.calls.length;
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(detail.mock.calls.length).toBeGreaterThan(count);
});

it('角色任务终态后的成员读取失败会继续刷新，恢复后显示新角色', async () => {
  const { listMembers } = mountDetail();
  await flushPromises();
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '同步')!
    .trigger('click');
  await flushPromises();
  completed = true;
  listMembers.mockRejectedValueOnce(new Error('成员网络临时失败'));
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(wrapper.get('tbody tr td[data-label="角色"]').text()).toBe('成员');
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(wrapper.get('tbody tr td[data-label="角色"]').text()).toBe('管理员');
});

it('成员退出受理后跟踪精确任务，成员读取临时失败恢复后移出已加入名单', async () => {
  const { detail, listMembers } = mountDetail({ leaving: true });
  await flushPromises();
  await wrapper
    .get('tbody tr')
    .findAll('button')
    .find((button) => button.text() === '退出工作区')!
    .trigger('click');
  await wrapper.get('#teamMemberLeaveForm').trigger('submit');
  await flushPromises();
  expect(wrapper.get('[aria-label="本页提交的工作区任务"]').text()).toContain('退出工作区');
  const taskLink = wrapper.get('[aria-label="本页提交的工作区任务"] button');
  await taskLink.trigger('click');
  expect(callbacks.openTask).toHaveBeenCalledWith('4001', '5001');
  completed = true;
  listMembers.mockRejectedValueOnce(new Error('读取成员临时失败'));
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(wrapper.find('td[data-label="成员"]').exists()).toBe(true);
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(tasksApi.detail).toHaveBeenCalledWith('4001', expect.any(AbortSignal));
  expect(detail.mock.calls.length).toBeGreaterThan(1);
  expect(wrapper.find('td[data-label="成员"]').exists()).toBe(false);
  expect(wrapper.get('[aria-label="本页提交的工作区任务"]').text()).toContain('已完成');
  const count = vi.mocked(tasksApi.detail).mock.calls.length;
  await vi.advanceTimersByTimeAsync(6000);
  expect(tasksApi.detail).toHaveBeenCalledTimes(count);
});

it('浏览器隐藏取消旧任务读取，恢复正常读取成员一次且慢读不会被静默刷新抢占', async () => {
  const { detail, listMembers } = mountDetail();
  await flushPromises();
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '同步')!
    .trigger('click');
  await flushPromises();

  const taskDetail = vi.mocked(tasksApi.detail);
  const terminal = {
    ok: true,
    task: { id: '4001', status: 'success', runs: [{ id: '5001', status: 'success' }] },
  } as OperationDetail;
  let finishOldTask!: (result: OperationDetail) => void;
  taskDetail.mockReturnValueOnce(
    new Promise((resolve) => {
      finishOldTask = resolve;
    }),
  );
  await vi.advanceTimersByTimeAsync(3000);
  expect(taskDetail).toHaveBeenCalledTimes(1);
  const oldSignal = taskDetail.mock.lastCall?.[1];

  const documentHidden = (hidden: boolean) => {
    Object.defineProperty(document, 'hidden', { configurable: true, value: hidden });
    document.dispatchEvent(new Event('visibilitychange'));
  };
  documentHidden(true);
  expect(oldSignal?.aborted).toBe(true);
  const beforeMembers = listMembers.mock.calls.length;
  const beforeDetail = detail.mock.calls.length;
  type MemberResponse = Awaited<ReturnType<TeamsApi['listMembers']>>;
  let finishMembers!: (result: MemberResponse) => void;
  listMembers.mockReturnValueOnce(
    new Promise((resolve) => {
      finishMembers = resolve;
    }),
  );
  taskDetail.mockResolvedValueOnce(terminal);
  documentHidden(false);
  await flushPromises();
  expect(listMembers).toHaveBeenCalledTimes(beforeMembers + 1);
  expect(detail).toHaveBeenCalledTimes(beforeDetail + 1);
  const restoredSignal = listMembers.mock.lastCall?.[2];

  finishOldTask(terminal);
  await flushPromises();
  expect(taskDetail).toHaveBeenCalledTimes(2);
  expect(listMembers).toHaveBeenCalledTimes(beforeMembers + 1);
  expect(detail).toHaveBeenCalledTimes(beforeDetail + 1);
  await vi.advanceTimersByTimeAsync(3000);
  expect(restoredSignal?.aborted).toBe(false);
  expect(listMembers).toHaveBeenCalledTimes(beforeMembers + 1);

  finishMembers({ items: [member], total: 1, page: 1, page_size: 20, revision: 'members:restored' });
  await flushPromises();
  completed = true;
  await vi.advanceTimersByTimeAsync(3000);
  expect(listMembers).toHaveBeenCalledTimes(beforeMembers + 2);
  expect(wrapper.get('tbody tr td[data-label="角色"]').text()).toBe('管理员');
});
