// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TeamsListView from './TeamsListView.vue';
import TeamMembersTab from './TeamMembersTab.vue';
import TeamInvitationsTab from './TeamInvitationsTab.vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamsHostCallbacks } from './contracts';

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

async function view(surface: Surface) {
  const read = vi.fn((query: { page?: number; page_size?: number }, _signal?: AbortSignal) =>
    Promise.resolve({
      items: [],
      total: 60,
      page: query.page || 1,
      page_size: query.page_size || 20,
      revision: 'search:1',
    }),
  );
  const api = {
    list: read,
    listMembers: (_team: string, ...args: Parameters<typeof read>) => read(...args),
    listInvitations: (_team: string, ...args: Parameters<typeof read>) => read(...args),
  } as unknown as TeamsApi;
  const wrapper = mount(surface.component, {
    attachTo: document.body,
    props: { api, callbacks, visible: true, ...(surface.method === 'list' ? {} : { teamId: '7' }) },
  });
  wrappers.push(wrapper);
  await flushPromises();
  return { wrapper, search: wrapper.get<HTMLInputElement>(`input[aria-label="${surface.label}"]`), read };
}

beforeEach(() => {
  vi.useFakeTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});
afterEach(() => {
  for (const wrapper of wrappers.splice(0)) wrapper.unmount();
  vi.useRealTimers();
});

for (const surface of surfaces) {
  const homepage = { page: 1, page_size: 20, include_facets: '1', ...surface.filters };
  describe(surface.label, () => {
    it('连续输入只在最后一次250ms后提交，在此之前翻页读取当前已提交条件', async () => {
      const { wrapper, search, read } = await view(surface);
      await search.setValue('a');
      await vi.advanceTimersByTimeAsync(100);
      await wrapper.get('.list-pagination__next').trigger('click');
      await flushPromises();
      await search.setValue('  ab  ');
      await vi.advanceTimersByTimeAsync(249);
      expect(read.mock.calls.map(([query]) => query)).toEqual([homepage, { ...homepage, page: 2 }]);
      await vi.advanceTimersByTimeAsync(1);
      expect(read.mock.calls.map(([query]) => query)).toEqual([
        homepage,
        { ...homepage, page: 2 },
        { ...homepage, q: 'ab' },
      ]);
    });

    it('中文组合与确认Enter不请求，组合结束后的回车只提交一次', async () => {
      const { search, read } = await view(surface);
      await search.setValue('old draft');
      await vi.advanceTimersByTimeAsync(100);
      await search.trigger('compositionstart');
      await search.setValue('zhong');
      const confirming = new KeyboardEvent('keydown', {
        key: 'Enter',
        bubbles: true,
        cancelable: true,
        isComposing: true,
      });
      search.element.dispatchEvent(confirming);
      expect(confirming.defaultPrevented).toBe(false);
      await vi.advanceTimersByTimeAsync(400);
      expect(read).toHaveBeenCalledTimes(1);
      search.element.value = '中文';
      await search.trigger('compositionend');
      const enter = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true });
      search.element.dispatchEvent(enter);
      expect(enter.defaultPrevented).toBe(true);
      await flushPromises();
      expect(read).toHaveBeenCalledTimes(2);
      await vi.advanceTimersByTimeAsync(250);
      expect(read.mock.calls.map(([query]) => query)).toEqual([homepage, { ...homepage, q: '中文' }]);
    });

    it('在同一事件轮提交并清除时取消待定防抖，最终条件只请求一次', async () => {
      const { wrapper, search, read } = await view(surface);
      await search.setValue('已有词');
      await vi.advanceTimersByTimeAsync(250);
      expect(read).toHaveBeenCalledTimes(2);
      await search.setValue('草稿');
      await vi.advanceTimersByTimeAsync(100);
      const enter = search.trigger('keydown', { key: 'Enter' });
      const clear = wrapper.get('button[aria-label="清空搜索"]').trigger('click');
      await Promise.all([enter, clear]);
      await vi.advanceTimersByTimeAsync(350);
      expect(read.mock.calls.map(([query]) => query)).toEqual([
        homepage,
        { ...homepage, q: '已有词' },
        homepage,
      ]);
      expect(search.element.value).toBe('');
    });

    it('清空尚未提交的草稿保持原页且没有网络读取', async () => {
      const { wrapper, search, read } = await view(surface);
      await wrapper.get('.list-pagination__next').trigger('click');
      await flushPromises();
      await search.setValue('草稿');
      await wrapper.get('button[aria-label="清空搜索"]').trigger('click');
      await vi.advanceTimersByTimeAsync(350);
      expect(read.mock.calls.map(([query]) => query)).toEqual([homepage, { ...homepage, page: 2 }]);
    });

    it('将词与首页提交时同步使旧读取失效，新结果和加载态归新读取', async () => {
      const { wrapper, search, read } = await view(surface);
      type Result = Awaited<ReturnType<typeof read>>;
      let resolveOld!: (value: Result) => void;
      let resolveNew!: (value: Result) => void;
      read.mockReturnValueOnce(
        new Promise<Result>((resolve) => {
          resolveOld = resolve;
        }),
      );
      read.mockReturnValueOnce(
        new Promise<Result>((resolve) => {
          resolveNew = resolve;
        }),
      );
      const old = wrapper.vm.refresh();
      const signal = read.mock.calls.at(-1)?.[1];
      await search.setValue('新词');
      expect(signal?.aborted).toBe(false);
      const submit = search.trigger('keydown', { key: 'Enter' });
      expect(signal?.aborted).toBe(true);
      await submit;
      await flushPromises();
      expect(read.mock.calls.at(-1)?.[0]).toEqual({ ...homepage, q: '新词' });
      const pagination = wrapper.get('.list-pagination');
      const response = (total: number) => ({
        items: [],
        total,
        page: 1,
        page_size: 20,
        revision: 'search:2',
      });
      resolveOld(response(99));
      await old;
      await flushPromises();
      expect(pagination.text()).not.toContain('共 99 条');
      expect(pagination.attributes('aria-busy')).toBe('true');
      resolveNew(response(71));
      await flushPromises();
      expect(pagination.text()).toContain('共 71 条');
      expect(pagination.attributes('aria-busy')).toBe('false');
    });
  });
}
