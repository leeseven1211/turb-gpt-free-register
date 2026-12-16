// @vitest-environment jsdom
import { mockTeamPhone, teamPhoneTools } from '../../../tests/support/teams/teamMobileTest';
import { DOMWrapper, flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import TeamsListView from './TeamsListView.vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamListQuery, TeamsHostCallbacks } from './contracts';

const wrappers: VueWrapper[] = [];
const base: TeamDTO = {
  id: '9007199254740993',
  revision: 1,
  workspace_id: 'query-workspace',
  name: '工作区甲',
  display_name: null,
  manager_account: { id: '31', email: 'manager@example.test', archived: false },
  role: 'owner',
  purchased_seats: 5,
  planned_member_limit: null,
  confirmed_member_count: 2,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: '2026-12-10T00:00:00Z',
};
function row(id: string, name: string): TeamDTO {
  return { ...base, id, name, workspace_id: `query-${id}` };
}
const pages = [
  [base, row('9007199254740994', '工作区乙')],
  [row('9007199254740995', '工作区丙'), row('9007199254740996', '工作区丁')],
];
const filtered = [row('9007199254740997', '筛选工作区戊'), row('9007199254740998', '筛选工作区己')];
function fixture() {
  const list = vi.fn<TeamsApi['list']>(async (query: TeamListQuery) => ({
    items: query.role ? filtered : pages[(query.page || 1) - 1] || [],
    total: 60,
    page: query.page || 1,
    page_size: query.page_size || 20,
    revision: 'query:1',
    facets: {
      role: [
        { value: 'owner', count: 30 },
        { value: 'member', count: 30 },
      ],
      last_sync_status: [],
    },
  }));
  const syncTeamsBulk = vi.fn<TeamsApi['syncTeamsBulk']>().mockResolvedValue({
    accepted_count: 2,
    reused_count: 0,
    skipped_count: 0,
  } as Awaited<ReturnType<TeamsApi['syncTeamsBulk']>>);
  const callbacks: TeamsHostCallbacks = {
    notify: vi.fn(),
    formatDateTime: (value) => value || '—',
    openTask: vi.fn(),
    openTasksForTeam: vi.fn(),
    openAccountDetail: vi.fn(),
    openAccountsCandidateMode: vi.fn(),
    onNavigation: vi.fn(),
  };
  const wrapper = mount(TeamsListView, {
    attachTo: document.body,
    props: { api: { list, syncTeamsBulk } as unknown as TeamsApi, visible: true, callbacks },
  });
  wrappers.push(wrapper);
  return { wrapper, list, syncTeamsBulk };
}
async function chooseRole(wrapper: VueWrapper, value: string) {
  await wrapper.get('thead button[aria-label="筛选管理母号"]').trigger('click');
  await flushPromises();
  await new DOMWrapper(document.body).get(`input[name="team-role"][value="${value}"]`).setValue(true);
  await flushPromises();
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

it('回车只提交一次，离散筛选读取已生效关键词，草稿继续防抖', async () => {
  vi.useFakeTimers();
  const { wrapper, list } = fixture();
  await flushPromises();
  const search = wrapper.get('input[aria-label="搜索工作区"]');
  await search.setValue('  alpha  ');
  await vi.advanceTimersByTimeAsync(100);
  expect(list).toHaveBeenCalledTimes(1);
  await search.trigger('keydown', { key: 'Enter' });
  await flushPromises();
  expect(list).toHaveBeenCalledTimes(2);
  expect(list.mock.lastCall?.[0]).toMatchObject({ q: 'alpha', page: 1 });
  await vi.advanceTimersByTimeAsync(149);
  expect(list).toHaveBeenCalledTimes(2);
  await vi.advanceTimersByTimeAsync(1);
  expect(list).toHaveBeenCalledTimes(2);
  await search.trigger('keydown', { key: 'Enter' });
  await search.setValue('alpha');
  await vi.advanceTimersByTimeAsync(250);
  expect(list).toHaveBeenCalledTimes(2);

  await search.setValue('  beta  ');
  await vi.advanceTimersByTimeAsync(100);
  await chooseRole(wrapper, 'member');
  expect(list.mock.lastCall?.[0]).toMatchObject({ q: 'alpha', role: 'member', page: 1 });
  await vi.advanceTimersByTimeAsync(150);
  expect(list).toHaveBeenCalledTimes(4);
  expect(list.mock.lastCall?.[0]).toMatchObject({ q: 'beta', role: 'member', page: 1 });
  await wrapper.get('[aria-label="清除关键词筛选"]').trigger('click');
  await vi.advanceTimersByTimeAsync(250);
  expect(list).toHaveBeenCalledTimes(5);
  expect(list.mock.lastCall?.[0]).toEqual({ page: 1, page_size: 20, include_facets: '1', role: 'member' });
});

it.each([1, 2])('在第 %s 页改条数只读取新条数首页，保留已提交筛选与选择', async (firstPage) => {
  const { wrapper, list } = fixture();
  await flushPromises();
  await chooseRole(wrapper, 'member');
  await wrapper.get('input[aria-label="选择工作区 筛选工作区戊"]').setValue(true);
  const before = list.mock.calls.length;
  if (firstPage === 2) {
    await wrapper.get('.list-pagination__next').trigger('click');
    await flushPromises();
  }
  const size = wrapper.get('select[aria-label="每页条数"]');
  await size.setValue('50');
  await flushPromises();
  await size.trigger('change');
  await flushPromises();
  expect(list.mock.calls.slice(before).map(([query]) => query)).toEqual([
    ...(firstPage === 2 ? [{ page: 2, page_size: 20, include_facets: '1', role: 'member' }] : []),
    { page: 1, page_size: 50, include_facets: '1', role: 'member' },
  ]);
  expect(size.element).toHaveProperty('value', '50');
  expect(wrapper.get('.ui-list-bulkbar__count').text()).toContain('1 个工作区');
});

it.each(['成功', '失败'] as const)('改条数后旧静默读取%s不更新列表、总数、错误或加载态', async (outcome) => {
  const { wrapper, list } = fixture();
  await flushPromises();
  await wrapper.get('.list-pagination__next').trigger('click');
  await flushPromises();
  type Result = Awaited<ReturnType<TeamsApi['list']>>;
  let finishOld!: (value: Result) => void;
  let failOld!: (cause: Error) => void;
  let finishNext!: (value: Result) => void;
  const old = new Promise<Result>((resolve, reject) => {
    finishOld = resolve;
    failOld = reject;
  });
  const next = new Promise<Result>((resolve) => {
    finishNext = resolve;
  });
  list.mockReturnValueOnce(old).mockReturnValueOnce(next);
  const before = list.mock.calls.length;
  const refreshing = wrapper.vm.refresh({ silent: true });
  const changeSize = wrapper.get('select[aria-label="每页条数"]').setValue('50');
  expect(list.mock.calls[before]?.[1]?.aborted).toBe(true);
  await changeSize;
  await flushPromises();
  expect(list.mock.calls.slice(before).map(([query]) => query)).toEqual([
    { page: 2, page_size: 20, include_facets: '0' },
    { page: 1, page_size: 50, include_facets: '1' },
  ]);
  const response = (items: TeamDTO[], total: number): Result => ({
    items,
    total,
    page: 1,
    page_size: 50,
    revision: 'query:next',
  });
  if (outcome === '成功') finishOld(response([row('11', '过期工作区')], 91));
  else failOld(new Error('旧请求失败'));
  await refreshing;
  await flushPromises();
  expect(wrapper.get('nav[aria-label="Team 工作区列表分页"]').attributes('aria-busy')).toBe('true');
  expect(wrapper.text()).not.toContain('过期工作区');
  expect(wrapper.text()).not.toContain('共 91 条');
  expect(wrapper.text()).not.toContain('旧请求失败');
  finishNext(response([row('12', '当前工作区')], 1));
  await flushPromises();
  expect(wrapper.text()).toContain('当前工作区');
  expect(wrapper.text()).toContain('共 1 条');
  expect(wrapper.get('nav[aria-label="Team 工作区列表分页"]').attributes('aria-busy')).toBe('false');
});

it('跨页和筛选保留选择，取消本页全选只移除本页并按完整ID批量同步', async () => {
  const { wrapper, syncTeamsBulk } = fixture();
  await flushPromises();
  await wrapper.get('input[aria-label="选择工作区 工作区甲"]').setValue(true);
  await wrapper.get('.list-pagination__next').trigger('click');
  await flushPromises();
  await wrapper.get('input[aria-label="选择工作区 工作区丙"]').setValue(true);
  await chooseRole(wrapper, 'member');
  expect(wrapper.get('.ui-list-bulkbar__count').text()).toContain('2 个工作区');
  await wrapper.get('input[aria-label="全选当前页工作区"]').setValue(true);
  expect(wrapper.get('.ui-list-bulkbar__count').text()).toContain('4 个工作区');
  await wrapper.get('input[aria-label="全选当前页工作区"]').setValue(false);
  expect(wrapper.get('.ui-list-bulkbar__count').text()).toContain('2 个工作区');
  await wrapper
    .findAll('button')
    .find((button) => button.text() === '同步选中')!
    .trigger('click');
  await flushPromises();
  expect(syncTeamsBulk).toHaveBeenCalledExactlyOnceWith(['9007199254740993', '9007199254740995']);
  expect(wrapper.find('.ui-list-bulkbar').exists()).toBe(false);
});

it('手机工作区只显示一套母号与同步筛选，切回表头保留条件和半选状态', async () => {
  const resize = mockTeamPhone();
  const { wrapper, list, syncTeamsBulk } = fixture();
  await flushPromises();
  const fields = ['管理母号', '最近同步'];
  const { selection, open } = teamPhoneTools(wrapper, '全选当前页工作区', fields);
  const role = await open('管理母号');
  expect(role.text()).toContain('30');
  await role.get('input[name="team-role"][value="member"]').setValue(true);
  await flushPromises();
  const sync = await open('最近同步');
  await sync.get('input[name="team-sync"][value="failed"]').setValue(true);
  await flushPromises();
  expect(list.mock.lastCall?.[0]).toMatchObject({ page: 1, role: 'member', last_sync_status: 'failed' });
  expect(document.querySelector('dialog[open]')).toBeNull();
  await selection.setValue(true);
  expect(wrapper.findAll('tbody input:checked')).toHaveLength(2);
  await wrapper.get('tbody input[type=checkbox]').setValue(false);
  expect(selection.element.indeterminate).toBe(true);
  await resize(681);
  expect(wrapper.findAll('.mobile-list-tools :is(button, input)')).toHaveLength(0);
  expect(wrapper.findAll('thead button[data-active]')).toHaveLength(2);
  expect(wrapper.get('thead input[aria-label="全选当前页工作区"]').element).toHaveProperty(
    'indeterminate',
    true,
  );
  await resize(1100);
  expect(wrapper.findAll('thead button[data-active]')).toHaveLength(2);
  expect(document.querySelector('dialog.choice-sheet')).toBeNull();
  await resize(390);
  const phone = teamPhoneTools(wrapper, '全选当前页工作区', fields);
  expect(phone.selection.element.indeterminate).toBe(true);
  const reopened = await phone.open('管理母号');
  expect(reopened.get('input[name="team-role"]:checked').element).toHaveProperty('value', 'member');
  await reopened.get('.list-filter-primary').trigger('click');
  expect(list).toHaveBeenCalledTimes(3);
  expect(syncTeamsBulk).not.toHaveBeenCalled();
});
