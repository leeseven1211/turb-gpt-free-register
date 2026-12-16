// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { TeamsApi } from '../../api/teams';
import TeamInvitationsTab from './TeamInvitationsTab.vue';
import TeamMembersTab from './TeamMembersTab.vue';
import TeamsListView from './TeamsListView.vue';
import type { TeamDTO, TeamInvitationDTO, TeamsHostCallbacks } from './contracts';

const surfaces = [
  { component: TeamsListView, label: '搜索工作区', method: 'list', filters: {} },
  {
    component: TeamMembersTab,
    label: '搜索工作区成员',
    method: 'listMembers',
    filters: { membership_state: 'joined', linked: 'all' },
  },
  { component: TeamInvitationsTab, label: '搜索邀请记录', method: 'listInvitations', filters: {} },
] as const;
type Surface = (typeof surfaces)[number];
const teamId = '9007199254740993';
const wrappers: VueWrapper[] = [];
const callbacks: TeamsHostCallbacks = {
  notify: vi.fn(),
  formatDateTime: (value) => value || '—',
  openTask: vi.fn(),
  openTasksForTeam: vi.fn(),
  openAccountDetail: vi.fn(),
  openAccountsCandidateMode: vi.fn(),
  onNavigation: vi.fn(),
};
const runningTeam: TeamDTO = {
  id: teamId,
  revision: 1,
  workspace_id: 'visibility-workspace',
  name: '正在同步的工作区',
  display_name: null,
  role: 'owner',
  manager_account: { id: '1', email: 'owner@example.test', archived: false },
  purchased_seats: 10,
  planned_member_limit: null,
  confirmed_member_count: 0,
  pending_invite_count: 0,
  processing_count: 0,
  last_synced_at: null,
  last_sync_status: 'running',
};

function setDocumentHidden(value: boolean): void {
  Object.defineProperty(document, 'hidden', { configurable: true, value });
  document.dispatchEvent(new Event('visibilitychange'));
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason: Error) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}

function listResult(total: number, items: (TeamDTO | TeamInvitationDTO)[] = [], page = 1, size = 20) {
  return { items, total, page, page_size: size, revision: 'visibility:1' };
}

async function view(
  surface: Surface,
  options: { items?: (TeamDTO | TeamInvitationDTO)[]; joinRequestId?: string } = {},
) {
  const read = vi.fn((query: { page: number; page_size: number }, _signal?: AbortSignal, _teamId?: string) =>
    Promise.resolve(listResult(60, options.items, query.page, query.page_size)),
  );
  const receiptRead = vi.fn().mockResolvedValue({ request: { status: 'preparing' } });
  const continueInvitation = vi.fn();
  const teamRead = (id: string, query: { page: number; page_size: number }, signal: AbortSignal) =>
    read(query, signal, id);
  const api = {
    list: read,
    listMembers: teamRead,
    listInvitations: teamRead,
    getJoinRequest: receiptRead,
    continueInvitation,
  } as unknown as TeamsApi;
  const wrapper = mount(surface.component, {
    attachTo: document.body,
    props: {
      api,
      callbacks,
      visible: true,
      ...(surface.method === 'list' ? {} : { teamId }),
      ...(options.joinRequestId ? { joinRequestId: options.joinRequestId } : {}),
    },
  });
  wrappers.push(wrapper);
  await flushPromises();
  return {
    wrapper,
    search: wrapper.get<HTMLInputElement>(`input[aria-label="${surface.label}"]`),
    read,
    receiptRead,
    continueInvitation,
  };
}

let originalHidden: PropertyDescriptor | undefined;
beforeEach(() => {
  vi.useFakeTimers();
  originalHidden = Object.getOwnPropertyDescriptor(document, 'hidden');
  setDocumentHidden(false);
});
afterEach(() => {
  for (const wrapper of wrappers.splice(0)) wrapper.unmount();
  if (originalHidden) Object.defineProperty(document, 'hidden', originalHidden);
  else Reflect.deleteProperty(document, 'hidden');
  vi.useRealTimers();
});

for (const surface of surfaces) {
  const homepage = { page: 1, page_size: 20, include_facets: '1', ...surface.filters };
  describe(surface.label, () => {
    it('浏览器初始隐藏时跳过读取，恢复后只提交最后条件一次', async () => {
      setDocumentHidden(true);
      const { wrapper, search, read } = await view(surface);
      await wrapper.vm.refresh();
      await search.setValue('旧词');
      await vi.advanceTimersByTimeAsync(500);
      await search.setValue('  最终词  ');
      expect(read).not.toHaveBeenCalled();

      setDocumentHidden(false);
      setDocumentHidden(false);
      await flushPromises();
      expect(read.mock.calls.map(([query]) => query)).toEqual([{ ...homepage, q: '最终词' }]);
      await vi.advanceTimersByTimeAsync(300);
      expect(read).toHaveBeenCalledOnce();
    });

    it('应用与浏览器页签都恢复后才读取一次最终首页', async () => {
      const { wrapper, search, read } = await view(surface);
      await wrapper.setProps({ visible: false });
      await search.setValue('最终词');
      setDocumentHidden(true);
      await wrapper.setProps({ visible: true });
      await wrapper.vm.refresh();
      expect(read.mock.calls.map(([query]) => query)).toEqual([homepage]);

      await wrapper.setProps({ visible: false });
      const reopen = wrapper.setProps({ visible: true });
      setDocumentHidden(false);
      await reopen;
      await flushPromises();
      await vi.advanceTimersByTimeAsync(300);
      expect(read.mock.calls.map(([query]) => query)).toEqual([homepage, { ...homepage, q: '最终词' }]);
    });

    it.each(['成功', '失败'] as const)(
      '隐藏时取消当前读取，迟到的旧%s不会覆盖恢复后的加载状态',
      async (outcome) => {
        const { wrapper, read } = await view(surface);
        const previous = deferred<ReturnType<typeof listResult>>();
        const current = deferred<ReturnType<typeof listResult>>();
        read.mockReturnValueOnce(previous.promise).mockReturnValueOnce(current.promise);
        const pending = wrapper.vm.refresh();
        const signal = read.mock.calls.at(-1)?.[1];
        setDocumentHidden(true);
        expect(signal?.aborted).toBe(true);
        await flushPromises();
        const pagination = wrapper.get('.list-pagination');
        expect(pagination.attributes('aria-busy')).toBe('false');

        setDocumentHidden(false);
        await flushPromises();
        expect(read).toHaveBeenCalledTimes(3);
        expect(pagination.attributes('aria-busy')).toBe('true');
        if (outcome === '成功') previous.resolve(listResult(99));
        else previous.reject(new Error('旧读取失败'));
        await pending;
        await flushPromises();
        expect(wrapper.text()).not.toContain('旧读取失败');
        expect(pagination.text()).not.toContain('共 99 条');
        expect(pagination.attributes('aria-busy')).toBe('true');
        current.resolve(listResult(71));
        await flushPromises();
        expect(pagination.text()).toContain('共 71 条');
        expect(pagination.attributes('aria-busy')).toBe('false');
      },
    );
  });
}

it('运行中的工作区隐藏时暂停轮询，恢复先普通读一次再等三秒静默读', async () => {
  const { wrapper, read } = await view(surfaces[0], { items: [runningTeam] });
  await wrapper.setProps({ visible: false });
  await vi.advanceTimersByTimeAsync(6000);
  expect(read).toHaveBeenCalledOnce();
  await wrapper.setProps({ visible: true });
  await flushPromises();
  expect(read.mock.calls.map(([query]) => query)).toEqual([
    { page: 1, page_size: 20, include_facets: '1' },
    { page: 1, page_size: 20, include_facets: '1' },
  ]);

  setDocumentHidden(false);
  await vi.advanceTimersByTimeAsync(2999);
  expect(read).toHaveBeenCalledTimes(2);
  await vi.advanceTimersByTimeAsync(1);
  expect(read.mock.calls.at(-1)?.[0]).toEqual({ page: 1, page_size: 20, include_facets: '0' });
  expect(read).toHaveBeenCalledTimes(3);
});

it('邀请隐藏时暂停列表和受理追踪，恢复后保留原批次并只读取一次', async () => {
  const requestId = '9007199254740996';
  const { wrapper, read, receiptRead } = await view(surfaces[2], { joinRequestId: requestId });
  expect(read).toHaveBeenCalledOnce();
  expect(receiptRead).toHaveBeenCalledOnce();

  const inflight = deferred<{ request: { status: string } }>();
  receiptRead.mockReturnValueOnce(inflight.promise);
  const refresh = wrapper.vm.refresh();
  await flushPromises();
  const readSignal = read.mock.calls.at(-1)?.[1];
  const receiptSignal = receiptRead.mock.calls.at(-1)?.[3];
  setDocumentHidden(true);
  expect(readSignal?.aborted).toBe(true);
  expect(receiptSignal?.aborted).toBe(true);
  await vi.advanceTimersByTimeAsync(6000);
  expect(read).toHaveBeenCalledTimes(2);
  expect(receiptRead).toHaveBeenCalledTimes(2);

  setDocumentHidden(false);
  await flushPromises();
  expect(read.mock.calls.at(-1)?.[0]).toEqual({
    page: 1,
    page_size: 20,
    include_facets: '1',
    join_request_id: requestId,
  });
  expect(receiptRead).toHaveBeenLastCalledWith(
    teamId,
    requestId,
    { page: 1, page_size: 1 },
    expect.any(AbortSignal),
  );
  expect(read).toHaveBeenCalledTimes(3);
  expect(receiptRead).toHaveBeenCalledTimes(3);
  inflight.resolve({ request: { status: 'success' } });
  await refresh;
  await vi.advanceTimersByTimeAsync(3000);
  expect(read.mock.calls.at(-1)?.[0]).toEqual({
    page: 1,
    page_size: 20,
    include_facets: '0',
    join_request_id: requestId,
  });
  expect(read).toHaveBeenCalledTimes(4);
  expect(receiptRead).toHaveBeenCalledTimes(4);
});

it('隐藏时切换 Team 和批次，恢复读取新 Team 的批次并丢弃原 Team 未提交的草稿', async () => {
  const { wrapper, search, read, receiptRead } = await view(surfaces[2], { joinRequestId: '51' });
  await search.setValue('已提交');
  await search.trigger('keydown', { key: 'Enter' });
  await flushPromises();
  setDocumentHidden(true);
  await wrapper.setProps({ visible: false });
  await search.setValue('旧工作区草稿');
  await wrapper.setProps({ teamId: '9007199254740995', joinRequestId: '52' });
  expect(read).toHaveBeenCalledTimes(2);
  expect(receiptRead).toHaveBeenCalledTimes(2);

  const reopen = wrapper.setProps({ visible: true });
  setDocumentHidden(false);
  await reopen;
  await flushPromises();
  await vi.advanceTimersByTimeAsync(300);
  expect(read).toHaveBeenCalledTimes(3);
  expect(read).toHaveBeenLastCalledWith(
    { page: 1, page_size: 20, include_facets: '1', join_request_id: '52', q: '已提交' },
    expect.any(AbortSignal),
    '9007199254740995',
  );
  expect(receiptRead).toHaveBeenCalledTimes(3);
  expect(receiptRead).toHaveBeenLastCalledWith(
    '9007199254740995',
    '52',
    { page: 1, page_size: 1 },
    expect.any(AbortSignal),
  );
  expect(search.element.value).toBe('已提交');
});

it('浏览器隐藏时保留同 Team 已受理邀请，从恢复后的普通读继续追踪且不重发写入', async () => {
  const row: TeamInvitationDTO = {
    id: '9007199254740998',
    team_id: teamId,
    remote_invitation_id: null,
    account: { id: '2', email: 'member@example.test', archived: false },
    email_snapshot: 'member@example.test',
    invitation_state: 'pending',
    membership_state: 'unconfirmed',
    last_verified_at: null,
    updated_at: '2026-12-12T00:00:00Z',
    latest_execution: {
      task_id: null,
      run_id: null,
      status: 'none',
      stage: null,
      waiting_reason_code: null,
      error_info: null,
    },
    actions: {
      continue: { enabled: true, reason_code: null },
      retry: { enabled: true, reason_code: null },
      view_task: { enabled: false, reason_code: null },
    },
  };
  const { wrapper, read, receiptRead, continueInvitation } = await view(surfaces[2], { items: [row] });
  const accepted = deferred<{ id: string; reused: boolean }>();
  continueInvitation.mockReturnValueOnce(accepted.promise);
  const action = wrapper.findAll('tbody button').find((button) => button.text() === '继续加入');
  expect(action).toBeDefined();
  await action?.trigger('click');
  expect(continueInvitation).toHaveBeenCalledWith(teamId, row.id);
  setDocumentHidden(true);
  accepted.resolve({ id: '57', reused: false });
  await flushPromises();
  expect(read).toHaveBeenCalledOnce();
  expect(receiptRead).not.toHaveBeenCalled();

  setDocumentHidden(false);
  await flushPromises();
  expect(continueInvitation).toHaveBeenCalledOnce();
  expect(read).toHaveBeenCalledTimes(2);
  expect(read.mock.calls.at(-1)?.[0]).toEqual({ page: 1, page_size: 20, include_facets: '1' });
  expect(receiptRead).toHaveBeenCalledExactlyOnceWith(
    teamId,
    '57',
    { page: 1, page_size: 1 },
    expect.any(AbortSignal),
  );
});
