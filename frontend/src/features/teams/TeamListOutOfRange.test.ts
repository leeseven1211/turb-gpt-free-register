// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { TeamsApi } from '../../api/teams';
import TeamInvitationsTab from './TeamInvitationsTab.vue';
import TeamMembersTab from './TeamMembersTab.vue';
import TeamsListView from './TeamsListView.vue';
import type { TeamDTO, TeamFacets, TeamInvitationDTO, TeamMemberDTO, TeamsHostCallbacks } from './contracts';

const surfaces = [
  { component: TeamsListView, search: '搜索工作区', table: 'TeamsListTable', method: 'list', filters: {} },
  {
    component: TeamMembersTab,
    search: '搜索工作区成员',
    table: 'TeamMembersTable',
    method: 'listMembers',
    filters: { membership_state: 'joined', linked: 'all' },
  },
  {
    component: TeamInvitationsTab,
    search: '搜索邀请记录',
    table: 'TeamInvitationsTable',
    method: 'listInvitations',
    filters: { join_request_id: '53' },
  },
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

function row(surface: Surface, id: string, label: string): TeamDTO | TeamMemberDTO | TeamInvitationDTO {
  const email = `${label}@example.test`;
  if (surface.method === 'listMembers') {
    return {
      id,
      team_id: teamId,
      remote_user_id: `user-${id}`,
      email,
      account: null,
      role: 'member',
      membership_state: 'joined',
      joined_at: null,
      last_verified_at: null,
      latest_task: null,
    };
  }
  if (surface.method === 'listInvitations') {
    return {
      id,
      team_id: teamId,
      remote_invitation_id: null,
      account: { id, email, archived: false },
      email_snapshot: email,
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
  }
  return {
    id,
    revision: 1,
    workspace_id: `workspace-${id}`,
    name: label,
    display_name: null,
    role: 'owner',
    manager_account: { id, email, archived: false },
    purchased_seats: 10,
    planned_member_limit: null,
    confirmed_member_count: 0,
    pending_invite_count: 0,
    processing_count: 0,
    last_sync_status: 'success',
    last_synced_at: null,
  };
}

function result(surface: Surface, page: number, total: number, label?: string, facets?: TeamFacets) {
  return {
    items: label ? [row(surface, String(100 + page), label)] : [],
    total,
    page,
    page_size: 20,
    facets,
    revision: 'out-of-range:1',
  };
}
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
async function view(surface: Surface, page = 3, receiptStatus = 'completed') {
  const read = vi.fn((query: { page: number; page_size: number }, _signal?: AbortSignal) =>
    Promise.resolve(result(surface, query.page, 60, `initial-page-${query.page}`)),
  );
  const getJoinRequest = vi.fn().mockResolvedValue({ request: { status: receiptStatus } });
  const relatedRead = (_teamId: string, ...args: Parameters<typeof read>) => read(...args);
  const api = {
    list: read,
    listMembers: relatedRead,
    listInvitations: relatedRead,
    getJoinRequest,
  } as unknown as TeamsApi;
  const wrapper = mount(surface.component, {
    attachTo: document.body,
    props: {
      api,
      callbacks,
      visible: true,
      ...(surface.method === 'list' ? {} : { teamId }),
      ...(surface.method === 'listInvitations' ? { joinRequestId: '53' } : {}),
    },
  });
  wrappers.push(wrapper);
  await flushPromises();
  if (page > 1) {
    await wrapper.get(`[aria-label="第 ${page} 页"]`).trigger('click');
    await flushPromises();
  }
  return { wrapper, read, getJoinRequest, pagination: wrapper.get('.list-pagination') };
}
let originalHidden: PropertyDescriptor | undefined;
function setDocumentHidden(value: boolean): void {
  Object.defineProperty(document, 'hidden', { configurable: true, value });
  document.dispatchEvent(new Event('visibilitychange'));
}
beforeEach(() => {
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
  const query = { page_size: 20, include_facets: '1', ...surface.filters };
  describe(surface.search, () => {
    it('第 3 页越界只补读第 2 页，期间保持加载并且只发布最终页分面、记录和回执', async () => {
      const { wrapper, read, getJoinRequest, pagination } = await view(surface, 1);
      const canSelectAcrossPages = surface.method !== 'listMembers';
      await wrapper.get('tbody input[type="checkbox"]').setValue(true);
      const search = wrapper.get(`input[aria-label="${surface.search}"]`);
      await search.setValue('已生效词');
      await search.trigger('keydown', { key: 'Enter' });
      await flushPromises();
      await wrapper.get('[aria-label="第 3 页"]').trigger('click');
      await flushPromises();
      const before = read.mock.calls.length;
      getJoinRequest.mockClear();
      const open = deferred<ReturnType<typeof result>>();
      const wrongFacets = { role: [{ value: 'owner', count: 999 }] };
      const rightFacets = { role: [{ value: 'owner', count: 13 }] };
      const table = wrapper.findComponent({ name: surface.table });
      read
        .mockResolvedValueOnce(result(surface, 3, 35, 'wrong-page-three', wrongFacets))
        .mockReturnValueOnce(open.promise);
      const refreshing = wrapper.vm.refresh();
      await flushPromises();
      expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
        { ...query, page: 3, q: '已生效词' },
        { ...query, page: 2, q: '已生效词' },
      ]);
      expect(pagination.attributes('aria-busy')).toBe('true');
      expect(wrapper.text()).not.toContain('wrong-page-three');
      expect(table.props('facets')).toEqual({});
      expect(getJoinRequest).not.toHaveBeenCalled();

      open.resolve(result(surface, 2, 35, 'correct-page-two', rightFacets));
      await refreshing;
      await flushPromises();
      expect(read.mock.calls).toHaveLength(before + 2);
      expect(wrapper.text()).toContain('correct-page-two');
      expect(table.props('facets')).toEqual(rightFacets);
      expect(pagination.text()).toContain('共 35 条');
      expect(pagination.get('[aria-current="page"]').text()).toBe('2');
      expect(pagination.attributes('aria-busy')).toBe('false');
      if (canSelectAcrossPages) expect(wrapper.get('.ui-list-bulkbar').text()).toContain('已跨页选中 1');
      else expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
      if (surface.method === 'listInvitations') {
        expect(getJoinRequest).toHaveBeenCalledExactlyOnceWith(
          teamId,
          '53',
          { page: 1, page_size: 1 },
          expect.any(AbortSignal),
        );
      }
    });

    it.each([
      { firstTotal: 0, finalTotal: 0, fixedPage: 1, exhausted: false },
      { firstTotal: 36, finalTotal: 12, fixedPage: 2, exhausted: true },
    ])(
      '连续收缩 $firstTotal → $finalTotal 时只按有效页补读一次',
      async ({ firstTotal, finalTotal, fixedPage, exhausted }) => {
        const { wrapper, read, getJoinRequest, pagination } = await view(surface);
        const before = read.mock.calls.length;
        getJoinRequest.mockClear();
        read
          .mockResolvedValueOnce(result(surface, 3, firstTotal, 'wrong-first-page'))
          .mockResolvedValueOnce(
            result(surface, fixedPage, finalTotal, exhausted ? 'wrong-second-page' : undefined),
          );
        await wrapper.vm.refresh();
        await flushPromises();
        expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
          { ...query, page: 3 },
          { ...query, page: fixedPage },
        ]);
        expect(wrapper.text()).not.toContain('wrong-first-page');
        expect(wrapper.text()).not.toContain('wrong-second-page');
        expect(pagination.text()).toContain(`共 ${finalTotal} 条`);
        expect(pagination.get('[aria-current="page"]').text()).toBe('1');
        expect(pagination.attributes('aria-busy')).toBe('false');
        if (exhausted) {
          expect(wrapper.text()).toContain('列表结果已变化，请刷新');
          expect(getJoinRequest).not.toHaveBeenCalled();
        } else if (surface.method === 'listInvitations') {
          expect(getJoinRequest).toHaveBeenCalledTimes(1);
        }
        read.mockResolvedValueOnce(result(surface, 1, finalTotal));
        await wrapper.vm.refresh();
        expect(read.mock.calls.at(-1)?.[0]).toEqual({ ...query, page: 1 });
      },
    );

    it('筛选变更后过期的越界读不能补读或更改最新状态', async () => {
      const { wrapper, read, pagination } = await view(surface);
      const before = read.mock.calls.length;
      const expired = deferred<ReturnType<typeof result>>();
      read.mockReturnValueOnce(expired.promise).mockResolvedValueOnce(result(surface, 1, 60, 'new-page-one'));

      const refresh = wrapper.vm.refresh();
      const signal = read.mock.calls.at(-1)?.[1];
      await flushPromises();
      const search = wrapper.get(`input[aria-label="${surface.search}"]`);
      await search.setValue('新筛选');
      await search.trigger('keydown', { key: 'Enter' });
      await flushPromises();
      expect(signal?.aborted).toBe(true);
      expired.resolve(result(surface, 3, 35, 'wrong-expired-page'));
      await refresh;
      await flushPromises();
      expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
        { ...query, page: 3 },
        { ...query, page: 1, q: '新筛选' },
      ]);
      expect(wrapper.text()).toContain('new-page-one');
      expect(wrapper.text()).not.toContain('wrong-expired-page');
      expect(pagination.text()).toContain('共 60 条');
      expect(pagination.attributes('aria-busy')).toBe('false');
    });
    it('补读在途时隐藏会取消旧读，恢复定位到新读取的有效页', async () => {
      const { wrapper, read, pagination } = await view(surface);
      const before = read.mock.calls.length;
      const expired = deferred<ReturnType<typeof result>>();
      read
        .mockResolvedValueOnce(result(surface, 3, 35))
        .mockReturnValueOnce(expired.promise)
        .mockResolvedValueOnce(result(surface, 2, 34, 'restored-page-two'));
      const pending = wrapper.vm.refresh();
      await flushPromises();
      const oldSignal = read.mock.calls.at(-1)?.[1];

      setDocumentHidden(true);
      expect(oldSignal?.aborted).toBe(true);
      setDocumentHidden(false);
      await flushPromises();
      expired.resolve(result(surface, 2, 8, 'wrong-expired-correction'));
      await pending;
      await flushPromises();
      expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
        { ...query, page: 3 },
        { ...query, page: 2 },
        { ...query, page: 2 },
      ]);
      expect(wrapper.text()).toContain('restored-page-two');
      expect(wrapper.text()).not.toContain('wrong-expired-correction');
      expect(wrapper.text()).not.toContain('列表结果已变化');
      expect(pagination.text()).toContain('共 34 条');
      expect(pagination.get('[aria-current="page"]').text()).toBe('2');
    });

    it('当前补读失败结束加载并提示错误，下次按已校正页重试', async () => {
      const { wrapper, read, getJoinRequest, pagination } = await view(surface);
      const before = read.mock.calls.length;
      getJoinRequest.mockClear();
      read
        .mockResolvedValueOnce(result(surface, 3, 36, 'wrong-failed-page'))
        .mockRejectedValueOnce(new Error('补读失败'));
      await wrapper.vm.refresh();
      await flushPromises();
      expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
        { ...query, page: 3 },
        { ...query, page: 2 },
      ]);
      expect(wrapper.text()).toContain('补读失败');
      expect(wrapper.text()).not.toContain('wrong-failed-page');
      expect(wrapper.text()).not.toContain('initial-page-3');
      expect(pagination.attributes('aria-busy')).toBe('false');
      expect(getJoinRequest).not.toHaveBeenCalled();
      read.mockResolvedValueOnce(result(surface, 2, 35, 'recovered-page-two'));
      await wrapper.vm.refresh();
      expect(read.mock.calls.at(-1)?.[0]).toEqual({ ...query, page: 2 });
      expect(wrapper.text()).toContain('recovered-page-two');
      expect(wrapper.text()).not.toContain('补读失败');
    });
  });
}

it('工作区静默补读期间翻页会取消补读，保留最新页与分面请求', async () => {
  const { wrapper, read } = await view(surfaces[0]);
  const before = read.mock.calls.length;
  const expired = deferred<ReturnType<typeof result>>();
  read
    .mockResolvedValueOnce(result(surfaces[0], 3, 35, 'wrong-silent-page'))
    .mockReturnValueOnce(expired.promise)
    .mockResolvedValueOnce(result(surfaces[0], 1, 60, 'new-page-after-silent'));
  const pending = wrapper.vm.refresh({ silent: true });
  await flushPromises();
  const signal = read.mock.calls.at(-1)?.[1];
  await wrapper.get('[aria-label="第 1 页"]').trigger('click');
  await flushPromises();
  expect(signal?.aborted).toBe(true);
  expired.resolve(result(surfaces[0], 2, 8, 'expired-silent-correction'));
  await pending;
  await flushPromises();
  expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
    { page: 3, page_size: 20, include_facets: '0' },
    { page: 2, page_size: 20, include_facets: '0' },
    { page: 1, page_size: 20, include_facets: '1' },
  ]);
  expect(wrapper.text()).toContain('new-page-after-silent');
  expect(wrapper.text()).not.toContain('expired-silent-correction');
});

it('邀请轮询越界以相同参数补读并且仅跟踪有效页的回执', async () => {
  vi.useFakeTimers();
  const surface = surfaces[2];
  const { wrapper, read, getJoinRequest } = await view(surface, 3, 'preparing');
  const before = read.mock.calls.length;
  getJoinRequest.mockClear();
  read
    .mockResolvedValueOnce(result(surface, 3, 35, 'wrong-poll-page'))
    .mockResolvedValueOnce(result(surface, 2, 35, 'correct-poll-page'));

  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(read.mock.calls.slice(before).map(([request]) => request)).toEqual([
    { page: 3, page_size: 20, include_facets: '0', join_request_id: '53' },
    { page: 2, page_size: 20, include_facets: '0', join_request_id: '53' },
  ]);
  expect(wrapper.text()).toContain('correct-poll-page');
  expect(wrapper.text()).not.toContain('wrong-poll-page');
  expect(getJoinRequest).toHaveBeenCalledExactlyOnceWith(
    teamId,
    '53',
    { page: 1, page_size: 1 },
    expect.any(AbortSignal),
  );
});
