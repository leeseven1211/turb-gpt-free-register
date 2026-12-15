// @vitest-environment jsdom
import { DOMWrapper, flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TeamsListView from './TeamsListView.vue';
import TeamDeleteModal from './TeamDeleteModal.vue';
import { createTeamsApi, type TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamsHostCallbacks } from './contracts';

const team: TeamDTO = {
  id: '9007199254740993',
  revision: 4,
  workspace_id: 'workspace-delete-test',
  name: '待删除工作区',
  display_name: null,
  manager_account: { id: '31', email: 'manager@example.test', archived: true },
  role: 'owner',
  purchased_seats: 5,
  planned_member_limit: null,
  confirmed_member_count: 2,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: '2026-12-02T01:00:00Z',
};
const mounted: VueWrapper[] = [];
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
function deferred<T>() {
  let resolve!: (value: T) => void, reject!: (error: unknown) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}
function list() {
  const api = {
    list: vi.fn(async () => ({ items: [team], total: 1, page: 1, page_size: 20, revision: 'teams:1' })),
    deleteTeam: vi.fn(async () => ({ team_id: team.id, deleted: true as const })),
  } as unknown as TeamsApi;
  const host = callbacks(),
    wrapper = mount(TeamsListView, {
      attachTo: document.body,
      props: { api, callbacks: host, visible: true },
    });
  mounted.push(wrapper);
  return { api, host, wrapper };
}
async function openMenu(wrapper: VueWrapper) {
  await wrapper.get('[aria-label="更多操作"]').trigger('click');
  await flushPromises();
  return new DOMWrapper(document.body).get('.tm-list-menu__panel');
}
beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  );
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '');
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open');
  };
});
afterEach(() => {
  for (const wrapper of mounted.splice(0)) wrapper.unmount();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe('Team 工作区删除与菜单', () => {
  it('菜单挂在表格外，保留原动作并提供删除入口，隐藏页面后关闭', async () => {
    const { wrapper, host } = list();
    await flushPromises();
    const panel = await openMenu(wrapper);
    expect(panel.element.closest('table')).toBeNull();
    expect(document.activeElement).toBe(panel.findAll('button')[0]!.element);
    expect(panel.text()).toContain('设置别名与上限');
    expect(panel.text()).toContain('更换管理母号');
    expect(panel.text()).toContain('删除工作区');
    await panel
      .findAll('button')
      .find((button) => button.text() === '查看相关任务')!
      .trigger('click');
    expect(host.openTasksForTeam).toHaveBeenCalledWith(team.id, team.name);
    await flushPromises();
    expect(document.querySelector('.tm-list-menu__panel')).toBeNull();
    await openMenu(wrapper);
    await wrapper.setProps({ visible: false });
    await flushPromises();
    expect(document.querySelector('.tm-list-menu__panel')).toBeNull();
  });
  it('滚动关闭浮层，删除须确认，取消不发送请求', async () => {
    const { wrapper, api } = list();
    await flushPromises();
    await openMenu(wrapper);
    await wrapper.get('.ui-table-scroll').trigger('scroll');
    await flushPromises();
    expect(document.querySelector('.tm-list-menu__panel')).toBeNull();
    const panel = await openMenu(wrapper);
    await panel
      .findAll('button')
      .find((button) => button.text() === '删除工作区')!
      .trigger('click');
    await flushPromises();
    const modal = wrapper.findComponent(TeamDeleteModal);
    expect(modal.get('dialog').attributes('open')).toBeDefined();
    expect(modal.text()).toContain(team.name);
    expect(modal.text()).toContain('保留账号和远端工作区');
    expect(api.deleteTeam).not.toHaveBeenCalled();
    await modal
      .findAll('button')
      .find((button) => button.text() === '取消')!
      .trigger('click');
    expect(api.deleteTeam).not.toHaveBeenCalled();
    expect(modal.get('dialog').attributes('open')).toBeUndefined();
    await flushPromises();
    expect(document.activeElement).toBe(wrapper.get('[aria-label="更多操作"]').element);
  });
  it('删除成功清理选择并刷新工作区列表', async () => {
    const { wrapper, api, host } = list();
    await flushPromises();
    await wrapper.get('tbody input[type="checkbox"]').setValue(true);
    const panel = await openMenu(wrapper);
    await panel
      .findAll('button')
      .find((button) => button.text() === '删除工作区')!
      .trigger('click');
    await flushPromises();
    vi.mocked(api.list).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
      revision: 'teams:2',
    });
    await wrapper.findComponent(TeamDeleteModal).get('form').trigger('submit');
    await flushPromises();
    expect(api.deleteTeam).toHaveBeenCalledWith(team.id, { expected_revision: 4 }, expect.any(AbortSignal));
    expect(host.notify).toHaveBeenCalledWith('已删除工作区「待删除工作区」的本地管理记录');
    expect(wrapper.text()).not.toContain('已跨页选中');
    expect(wrapper.text()).toContain('还没有绑定的 Team 工作区');
  });
  it('重复提交只发送一次，失败保留弹窗并显示具体原因', async () => {
    const pending = deferred<{ team_id: string; deleted: true }>(),
      api = { deleteTeam: vi.fn(() => pending.promise) } as unknown as TeamsApi;
    const wrapper = mount(TeamDeleteModal, {
      attachTo: document.body,
      props: { api, team, open: true, visible: true },
    });
    mounted.push(wrapper);
    await wrapper.get('form').trigger('submit');
    await wrapper.get('form').trigger('submit');
    expect(api.deleteTeam).toHaveBeenCalledTimes(1);
    expect(wrapper.get<HTMLButtonElement>('button[type="submit"]').element.disabled).toBe(true);
    pending.reject(new Error('工作区仍有活跃任务，请稍后删除'));
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain('工作区仍有活跃任务');
    expect(wrapper.emitted('deleted')).toBeUndefined();
    expect(wrapper.get('dialog').attributes('open')).toBeDefined();
  });
  it.each([
    { label: '一次收缩', correctedTotal: 100, expectedPage: 2 },
    { label: '连续收缩', correctedTotal: 49, expectedPage: 1 },
  ])('末页删除遇到$label，只写一次、只补读一次并保留其他选区', async ({ correctedTotal, expectedPage }) => {
    const first = { ...team, id: '42', name: '首页保留工作区' };
    const second = { ...team, id: '43', name: '第二页保留工作区' };
    const deletion = deferred<Response>();
    const correction = deferred<Response>();
    const json = (data: unknown) => new Response(JSON.stringify({ ok: true, data }));
    const pageResponse = (items: TeamDTO[], total: number, page: number, pageSize = 50) =>
      json({ items, total, page, page_size: pageSize, revision: 'teams:fixture' });
    let deleted = false;
    let corrected = false;
    const fetcher = vi.fn(async (url: string, options?: RequestInit) => {
      if (options?.method === 'DELETE') return deletion.promise;
      const { searchParams } = new URL(url, window.location.origin);
      const page = Number(searchParams.get('page'));
      const pageSize = Number(searchParams.get('page_size'));
      if (!deleted)
        return pageResponse([page === 1 ? first : page === 2 ? second : team], 101, page, pageSize);
      if (page === 3) return pageResponse([], 100, page);
      if (!corrected && page === 2) {
        corrected = true;
        return correction.promise;
      }
      return pageResponse(page === 1 ? [first] : [second], correctedTotal, page);
    });
    vi.stubGlobal('fetch', fetcher);
    const host = callbacks();
    const wrapper = mount(TeamsListView, {
      attachTo: document.body,
      props: { api: createTeamsApi(), callbacks: host, visible: true },
    });
    mounted.push(wrapper);
    await flushPromises();
    const search = wrapper.get('input[aria-label="搜索工作区"]');
    await search.setValue('工作区');
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    const size = wrapper.get<HTMLSelectElement>('select[aria-label="每页条数"]');
    await size.setValue('50');
    await flushPromises();
    const select = (item: TeamDTO) =>
      wrapper.get<HTMLInputElement>(`input[aria-label="选择工作区 ${item.name}"]`);
    const nextPage = () => wrapper.get<HTMLButtonElement>('.list-pagination__next');
    await select(first).setValue(true);
    await nextPage().trigger('click');
    await flushPromises();
    await select(second).setValue(true);
    await nextPage().trigger('click');
    await flushPromises();
    await select(team).setValue(true);
    expect(wrapper.text()).toContain('已跨页选中 3 个工作区');
    expect(wrapper.get('[aria-current="page"]').text()).toBe('3');

    const panel = await openMenu(wrapper);
    await panel
      .findAll('button')
      .find((button) => button.text() === '删除工作区')!
      .trigger('click');
    const dialog = wrapper.findComponent(TeamDeleteModal);
    const urlBeforeDelete = window.location.href;
    fetcher.mockClear();
    const calls = () =>
      fetcher.mock.calls.map(([url, options]) => {
        const { pathname, searchParams } = new URL(url, window.location.origin);
        return [options?.method || 'GET', pathname, Object.fromEntries(searchParams)];
      });
    const deleteCall = ['DELETE', `/api/teams/${team.id}`, {}];
    const pageCall = (page: number) => [
      'GET',
      '/api/teams',
      { page: String(page), page_size: '50', include_facets: '1', q: '工作区' },
    ];

    await dialog.get('form').trigger('submit');
    await dialog.get('form').trigger('submit');
    expect(calls()).toEqual([deleteCall]);
    expect(fetcher.mock.calls[0]?.[1]?.body).toBe('{"expected_revision":4}');
    expect(new Headers(fetcher.mock.calls[0]?.[1]?.headers).get('Idempotency-Key')).toBeTruthy();
    deleted = true;
    deletion.resolve(json({ team_id: team.id, deleted: true }));
    await flushPromises();
    expect(calls()).toEqual([deleteCall, pageCall(3), pageCall(2)]);
    expect(wrapper.get('.list-pagination').attributes('aria-busy')).toBe('true');
    expect(wrapper.text()).toContain('已跨页选中 2 个工作区');
    expect(wrapper.find(`input[aria-label="选择工作区 ${team.name}"]`).exists()).toBe(false);

    correction.resolve(pageResponse(correctedTotal === 100 ? [second] : [], correctedTotal, 2));
    await flushPromises();
    expect(calls()).toEqual([deleteCall, pageCall(3), pageCall(2)]);
    expect(wrapper.get('[aria-current="page"]').text()).toBe(String(expectedPage));
    expect(wrapper.get('.list-pagination').attributes('aria-busy')).toBe('false');
    expect(size.element.value).toBe('50');
    expect(nextPage().element.disabled).toBe(true);
    expect(window.location.href).toBe(urlBeforeDelete);
    expect(host.notify).toHaveBeenCalledExactlyOnceWith('已删除工作区「待删除工作区」的本地管理记录');
    expect(dialog.get('dialog').attributes('open')).toBeUndefined();
    if (expectedPage === 2) {
      expect(select(second).element.checked).toBe(true);
    } else {
      expect(wrapper.get('[role="alert"]').text()).toContain('列表结果已变化，请刷新后重试。');
      expect(wrapper.find('tbody input[type="checkbox"]').exists()).toBe(false);
    }

    await wrapper.vm.refresh();
    await flushPromises();
    expect(calls()).toEqual([deleteCall, pageCall(3), pageCall(2), pageCall(expectedPage)]);
    expect(select(expectedPage === 1 ? first : second).element.checked).toBe(true);
    expect(wrapper.text()).toContain('已跨页选中 2 个工作区');
  });
  it('切换目标后旧删除回包不关闭新弹窗或触发删除事件', async () => {
    const pending = deferred<{ team_id: string; deleted: true }>(),
      api = { deleteTeam: vi.fn(() => pending.promise) } as unknown as TeamsApi;
    const wrapper = mount(TeamDeleteModal, {
      attachTo: document.body,
      props: { api, team, open: true, visible: true },
    });
    mounted.push(wrapper);
    await wrapper.get('form').trigger('submit');
    await wrapper.setProps({ team: { ...team, id: '42', name: '新工作区' } });
    pending.resolve({ team_id: team.id, deleted: true });
    await flushPromises();
    expect(wrapper.emitted('deleted')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
    expect(wrapper.text()).toContain('新工作区');
    expect(wrapper.get<HTMLButtonElement>('button[type="submit"]').element.disabled).toBe(false);
  });
  it('删除提交中保持确认框打开，取消、Escape 和遮罩都不能丢弃已提交结果', async () => {
    const pending = deferred<{ team_id: string; deleted: true }>(),
      api = { deleteTeam: vi.fn(() => pending.promise) } as unknown as TeamsApi;
    const wrapper = mount(TeamDeleteModal, {
      attachTo: document.body,
      props: { api, team, open: true, visible: true },
    });
    mounted.push(wrapper);
    await wrapper.get('form').trigger('submit');
    await wrapper.get('[aria-label="关闭删除工作区弹窗"]').trigger('click');
    await wrapper.get('dialog').trigger('cancel');
    await wrapper.get('dialog').trigger('click');
    expect(wrapper.emitted('close')).toBeUndefined();
    pending.resolve({ team_id: team.id, deleted: true });
    await flushPromises();
    expect(wrapper.emitted('deleted')).toEqual([[team.id]]);
  });
});
