// @vitest-environment jsdom
import { mockTeamPhone, teamPhoneTools } from '../../../tests/support/teams/teamMobileTest';
import { DOMWrapper, flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import TeamInvitationsTab from './TeamInvitationsTab.vue';
import type { TeamsApi } from '../../api/teams';
import type { JoinRequestDTO, TeamInvitationDTO, TeamsHostCallbacks } from './contracts';

const wrappers: VueWrapper[] = [];
function invitation(id: string, inviteOnly = false): TeamInvitationDTO {
  return {
    id,
    team_id: '7',
    remote_invitation_id: null,
    account: inviteOnly ? null : { id: '3001', email: `member-${id}@example.test`, archived: false },
    email_snapshot: `member-${id}@example.test`,
    invitation_state: 'pending',
    membership_state: 'unconfirmed',
    last_verified_at: null,
    updated_at: '2026-12-10T00:00:00Z',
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
function receipt(id: string): JoinRequestDTO {
  return {
    id,
    team_id: '7',
    operation: 'retry',
    accepted: true,
    reused: false,
    status: 'preparing',
    waiting_reason_code: null,
    selection_id: null,
    selection_revision: null,
    batch_id: '9201',
    task_id: '9301',
    run_id: '9401',
    created_at: '2026-12-10T00:00:00Z',
    counts: {
      requested_count: 3,
      unique_count: 3,
      duplicate_count: 0,
      pending_count: 3,
      accepted_count: 0,
      reused_count: 0,
      skipped_count: 0,
      failed_count: 0,
    },
    capacity: {
      basis: 'purchased_seats',
      purchased_seats: 10,
      planned_member_limit: null,
      effective_limit: 10,
      occupied_count: 1,
      available_count: 9,
      additional_required: null,
      can_submit: true,
      blocking_reason_code: null,
    },
    items_url: `/api/teams/7/join-requests/${id}`,
  };
}
const pages = [
  [invitation('9007199254740993'), invitation('9007199254740994')],
  [invitation('9007199254740995', true), invitation('9007199254740996')],
];
function fixture(joinRequestId = '') {
  const listInvitations = vi.fn<TeamsApi['listInvitations']>(async (_teamId, query) => ({
    items: pages[(query.page || 1) - 1] || [],
    total: 60,
    page: query.page || 1,
    page_size: query.page_size || 20,
    revision: 'invitation-query:1',
    facets: { invitation_state: [], membership_state: [], execution_status: [], stage: [] },
  }));
  const getJoinRequest = vi.fn<TeamsApi['getJoinRequest']>(async (_teamId, id) => ({
    request: receipt(id),
    items: [],
    total: 0,
    page: 1,
    page_size: 1,
    revision: 'receipt-query:1',
  }));
  const retryInvitationsBulk = vi.fn<TeamsApi['retryInvitationsBulk']>().mockResolvedValue(receipt('9102'));
  const callbacks: TeamsHostCallbacks = {
    notify: vi.fn(),
    formatDateTime: (value) => value || '—',
    openTask: vi.fn(),
    openTasksForTeam: vi.fn(),
    openAccountDetail: vi.fn(),
    openAccountsCandidateMode: vi.fn(),
    onNavigation: vi.fn(),
  };
  const wrapper = mount(TeamInvitationsTab, {
    attachTo: document.body,
    props: {
      api: { listInvitations, getJoinRequest, retryInvitationsBulk } as unknown as TeamsApi,
      teamId: '7',
      visible: true,
      callbacks,
      joinRequestId,
    },
  });
  wrappers.push(wrapper);
  return { wrapper, listInvitations, getJoinRequest, retryInvitationsBulk };
}
beforeEach(() => {
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
});
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

it('清除入组批次筛选与宿主回声后仍追踪原受理请求并继续轮询', async () => {
  vi.useFakeTimers();
  const { wrapper, listInvitations, getJoinRequest } = fixture('9101');
  await flushPromises();
  expect(listInvitations.mock.lastCall?.[1]).toMatchObject({ join_request_id: '9101' });
  await wrapper.get('[aria-label="清除批次过滤"]').trigger('click');
  await wrapper.setProps({ joinRequestId: '' });
  await flushPromises();
  expect(wrapper.emitted('clear-join-request')).toHaveLength(1);
  expect(listInvitations.mock.lastCall?.[1]).not.toHaveProperty('join_request_id');
  const reads = listInvitations.mock.calls.length;
  await vi.advanceTimersByTimeAsync(3000);
  await flushPromises();
  expect(listInvitations).toHaveBeenCalledTimes(reads + 1);
  expect(listInvitations.mock.lastCall?.[1]).toMatchObject({ include_facets: '0' });
  expect(listInvitations.mock.lastCall?.[1]).not.toHaveProperty('join_request_id');
  expect(getJoinRequest).toHaveBeenLastCalledWith(
    '7',
    '9101',
    { page: 1, page_size: 1 },
    expect.any(AbortSignal),
  );
});

it('邀请搜索从第二页按一次回车提交首页并保留入组批次', async () => {
  vi.useFakeTimers();
  const { wrapper, listInvitations } = fixture('9101');
  await flushPromises();
  await wrapper.get('.list-pagination__next').trigger('click');
  await flushPromises();
  const before = listInvitations.mock.calls.length;
  const search = wrapper.get('[aria-label="搜索邀请记录"]');
  await search.setValue('  alpha  ');
  await vi.advanceTimersByTimeAsync(100);
  expect(listInvitations).toHaveBeenCalledTimes(before);
  await search.trigger('keydown', { key: 'Enter' });
  await flushPromises();
  expect(listInvitations).toHaveBeenCalledTimes(before + 1);
  await vi.advanceTimersByTimeAsync(150);
  expect(listInvitations.mock.calls.slice(before).map(([, query]) => query)).toEqual([
    { q: 'alpha', page: 1, page_size: 20, include_facets: '1', join_request_id: '9101' },
  ]);
});

it.each([1, 2])('在第 %s 页改条数只读取新条数首页，保留入组批次筛选与选择', async (firstPage) => {
  const { wrapper, listInvitations, getJoinRequest } = fixture('9101');
  await flushPromises();
  await wrapper.get('tbody input[type="checkbox"]').setValue(true);
  const before = listInvitations.mock.calls.length;
  if (firstPage === 2) {
    await wrapper.get('.list-pagination__next').trigger('click');
    await flushPromises();
  }
  const beforeTracking = getJoinRequest.mock.calls.length;
  const size = wrapper.get('select[aria-label="每页条数"]');
  await size.setValue('50');
  await flushPromises();
  await size.trigger('change');
  await flushPromises();
  expect(listInvitations.mock.calls.slice(before).map(([, query]) => query)).toEqual([
    ...(firstPage === 2 ? [{ page: 2, page_size: 20, include_facets: '1', join_request_id: '9101' }] : []),
    { page: 1, page_size: 50, include_facets: '1', join_request_id: '9101' },
  ]);
  expect(getJoinRequest.mock.calls.slice(beforeTracking)).toEqual([
    ['7', '9101', { page: 1, page_size: 1 }, expect.any(AbortSignal)],
  ]);
  expect(getJoinRequest.mock.lastCall?.[3]).toBe(listInvitations.mock.lastCall?.[2]);
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('已跨页选中 1 条');
});

it('混合外部邀请跨页选择保留精确ID，全选取消只清本页并按混合语义批量重试', async () => {
  const { wrapper, retryInvitationsBulk } = fixture();
  await flushPromises();
  await wrapper.get('tbody input[type="checkbox"]').setValue(true);
  await wrapper.get('.list-pagination__next').trigger('click');
  await flushPromises();
  await wrapper.get('thead input[type="checkbox"]').setValue(true);
  expect(wrapper.findAll('button').map((button) => button.text())).toContain('批量重试处理');
  expect(wrapper.findAll('button').map((button) => button.text())).not.toContain('批量继续加入');
  await wrapper.get('thead input[type="checkbox"]').setValue(false);
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('已跨页选中 1 条');
  await wrapper.get('thead input[type="checkbox"]').setValue(true);
  await wrapper.get('thead button[aria-label="筛选业务事实"]').trigger('click');
  await flushPromises();
  await new DOMWrapper(document.body).get('[aria-label="筛选成员状态"]').setValue('joined');
  await flushPromises();
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('已跨页选中 3 条');
  expect(wrapper.findAll('button').map((button) => button.text())).not.toContain('批量继续加入');
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '批量重试处理')!
    .trigger('click');
  await flushPromises();
  expect(retryInvitationsBulk).toHaveBeenCalledExactlyOnceWith('7', [
    '9007199254740993',
    '9007199254740995',
    '9007199254740996',
  ]);
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
});

it('手机邀请保留跨页选择，业务和执行两组筛选可连续修改并独立清除', async () => {
  mockTeamPhone();
  const { wrapper, listInvitations, retryInvitationsBulk } = fixture();
  await flushPromises();
  const { selection, open } = teamPhoneTools(wrapper, '全选当前页邀请记录', ['业务事实', '执行与阶段']);
  await wrapper.get('tbody input[type=checkbox]').setValue(true);
  expect(selection.element.indeterminate).toBe(true);
  await wrapper.get('.list-pagination__next').trigger('click');
  await flushPromises();
  expect(selection.element.indeterminate).toBe(false);
  await selection.setValue(true);
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('已跨页选中 3 条');
  await selection.setValue(false);
  expect(wrapper.get('.ui-list-bulkbar').text()).toContain('已跨页选中 1 条');
  const business = await open('业务事实');
  await business.get('select[aria-label="筛选邀请状态"]').setValue('pending');
  await business.get('select[aria-label="筛选成员状态"]').setValue('joined');
  await business.get('.list-filter-primary').trigger('click');
  await flushPromises();
  const execution = await open('执行与阶段');
  await execution.get('select[aria-label="筛选执行状态"]').setValue('failed');
  await execution.get('select[aria-label="筛选当前阶段"]').setValue('invite');
  expect(listInvitations.mock.lastCall?.[1]).toMatchObject({
    page: 1,
    invitation_state: 'pending',
    membership_state: 'joined',
    execution_status: 'failed',
    stage: 'invite',
  });
  await execution.get('.list-filter-actions button:first-child').trigger('click');
  await flushPromises();
  expect(listInvitations.mock.lastCall?.[1]).toEqual({
    page: 1,
    page_size: 20,
    include_facets: '1',
    invitation_state: 'pending',
    membership_state: 'joined',
  });
  expect(listInvitations).toHaveBeenCalledTimes(7);
  expect(selection.element.indeterminate).toBe(true);
  expect(retryInvitationsBulk).not.toHaveBeenCalled();
});
