// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { createTeamsApi, type TeamsApi } from '../../api/teams';
import TeamCandidatePickerModal from './TeamCandidatePickerModal.vue';
import type { TeamCandidateDTO, TeamDTO } from './contracts';

const team: TeamDTO = {
  id: '9007199254740993',
  revision: 1,
  workspace_id: 'candidate-query-workspace',
  name: '候选测试工作区',
  display_name: null,
  manager_account: { id: '10', email: 'owner@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: null,
  confirmed_member_count: 0,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: null,
};
const filters = { page_size: 20, scope: 'unassigned', archived: '0' };
const mounted: VueWrapper[] = [];

function candidate(id: string, email: string): TeamCandidateDTO {
  return {
    account: { id, email, archived: false },
    category: 'new',
    auth_capability: 'available',
    has_access_token: true,
    has_password: true,
    totp_enabled: true,
    email_status: 'unmarked',
    other_teams: [],
    disabled: false,
    reason_code: null,
  };
}

function response(page: number, total: number, email?: string) {
  return {
    items: email ? [candidate(String(100 + page), email)] : [],
    total,
    page,
    page_size: 20,
    revision: 'candidate-query:1',
  };
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

async function view() {
  const list = vi.fn<TeamsApi['listCandidates']>(async (_id, query) => {
    const page = query.page || 1;
    return response(page, 60, `page-${page}@example.test`);
  });
  const wrapper = mount(TeamCandidatePickerModal, {
    attachTo: document.body,
    props: { api: { listCandidates: list } as unknown as TeamsApi, team, open: true, visible: true },
  });
  mounted.push(wrapper);
  await flushPromises();
  const button = (label: string) => wrapper.findAll('button').find((button) => button.text() === label)!;
  const requests = () => list.mock.calls.map(([, query]) => query);
  const search = wrapper.get<HTMLInputElement>('input[aria-label="搜索候选账号"]');
  return { wrapper, list, button, search, requests };
}

let originalHidden: PropertyDescriptor | undefined;
beforeEach(() => {
  vi.useFakeTimers();
  originalHidden = Object.getOwnPropertyDescriptor(document, 'hidden');
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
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
  if (originalHidden) Object.defineProperty(document, 'hidden', originalHidden);
  else Reflect.deleteProperty(document, 'hidden');
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

describe('候选弹窗搜索与筛选', () => {
  it('候选请求保留精确 URL，历史空邮箱的勾选仅回填账号 ID', async () => {
    const accountId = '9007199254740999';
    const historicalCandidate = {
      ...candidate(accountId, ''),
      account: { id: accountId, email: null, archived: true },
    };
    const fetch = vi.fn<typeof globalThis.fetch>(async (path) => {
      const items = String(path).includes('archived=all') ? [historicalCandidate] : [];
      const data = { ...response(1, items.length), items };
      const raw = JSON.stringify({ ok: true, data }).replace(JSON.stringify(accountId), accountId);
      return new Response(raw, { headers: { 'Content-Type': 'application/json' } });
    });
    vi.stubGlobal('fetch', fetch);
    const wrapper = mount(TeamCandidatePickerModal, {
      attachTo: document.body,
      props: { api: createTeamsApi(), team, open: true, visible: true },
    });
    mounted.push(wrapper);
    await flushPromises();
    const endpoint = '/api/teams/9007199254740993/candidates';
    expect(fetch.mock.calls.map(([path]) => path)).toEqual([
      endpoint + '?page_size=20&scope=unassigned&archived=0&page=1',
    ]);
    expect(fetch.mock.calls[0]?.[1]?.signal).toBeInstanceOf(AbortSignal);

    const button = (label: string) => wrapper.findAll('button').find((button) => button.text() === label)!;
    for (const label of ['仅未归属任何 Team', '包含归档账号', '有 Token', '有密码', '已启用 2FA']) {
      await button(label).trigger('click');
    }
    const search = wrapper.get('input[aria-label="搜索候选账号"]');
    await search.setValue('  研发 +&  ');
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    expect(fetch.mock.calls.at(-1)?.[0]).toBe(
      endpoint +
        '?page_size=20&q=%E7%A0%94%E5%8F%91+%2B%26&scope=all&archived=all&has_access_token=true&has_password=true&totp_enabled=true&page=1',
    );

    const row = wrapper.get('.tm-candidate-row');
    expect(row.text()).toContain('#' + accountId);
    expect(row.text()).toContain('已归档');
    expect(row.text()).toContain('可加入');
    await row.get('input[type="checkbox"]').setValue(true);
    await button('下一步：本地预览与席位核对').trigger('click');
    expect(wrapper.emitted('confirmCandidates')).toEqual([[{ accountIds: [accountId], expectedEmails: {} }]]);
  });

  it('翻页携带已提交关键词，搜索草稿不进入分页请求', async () => {
    const { button, search, requests } = await view();
    await search.setValue('已提交');
    await vi.advanceTimersByTimeAsync(260);
    await search.setValue('  最终词  ');
    await vi.advanceTimersByTimeAsync(100);
    await button('下一页').trigger('click');
    await flushPromises();
    expect(requests()).toEqual([
      { ...filters, page: 1 },
      { ...filters, page: 1, q: '已提交' },
      { ...filters, page: 2, q: '已提交' },
    ]);
  });

  it('第二页输入后回车，只提交一次新词和首页并取消剩余防抖', async () => {
    const { wrapper, button, search, requests } = await view();
    await button('下一页').trigger('click');
    await flushPromises();
    await search.setValue('  最终词  ');
    await vi.advanceTimersByTimeAsync(100);
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    expect(wrapper.text()).toContain('第 1 / 3 页');
    expect(requests().at(-1)).toEqual({ ...filters, page: 1, q: '最终词' });
    await vi.advanceTimersByTimeAsync(260);
    expect(requests()).toEqual([
      { ...filters, page: 1 },
      { ...filters, page: 2 },
      { ...filters, page: 1, q: '最终词' },
    ]);
  });

  it('第二页清除尚未提交的草稿不发读取且保持当前页', async () => {
    const { wrapper, button, search, requests } = await view();
    await button('下一页').trigger('click');
    await flushPromises();
    await search.setValue('未提交词');
    await vi.advanceTimersByTimeAsync(100);
    await wrapper.get('button[aria-label="清空搜索"]').trigger('click');
    await vi.advanceTimersByTimeAsync(350);
    expect(search.element.value).toBe('');
    expect(wrapper.text()).toContain('第 2 / 3 页');
    expect(requests()).toEqual([
      { ...filters, page: 1 },
      { ...filters, page: 2 },
    ]);
  });

  it('离散筛选保留已提交词及各自参数，待定词到 260ms 后才作为首页条件', async () => {
    const { button, search, requests } = await view();
    await search.setValue('原关键词');
    await vi.advanceTimersByTimeAsync(260);
    await button('下一页').trigger('click');
    await flushPromises();
    await search.setValue('新草稿');
    const newFilters: Record<string, string | number> = { ...filters };
    const labelsAndFilters = [
      ['仅未归属任何 Team', 'scope', 'all'],
      ['有 Token', 'has_access_token', 'true'],
      ['有密码', 'has_password', 'true'],
      ['已启用 2FA', 'totp_enabled', 'true'],
      ['包含归档账号', 'archived', 'all'],
    ] as const;
    for (const [label, key, value] of labelsAndFilters) {
      await button(label).trigger('click');
      await flushPromises();
      newFilters[key] = value;
      expect(requests().at(-1)).toEqual({ ...newFilters, page: 1, q: '原关键词' });
    }
    await vi.advanceTimersByTimeAsync(259);
    expect(requests()).toHaveLength(8);
    await vi.advanceTimersByTimeAsync(1);
    expect(requests()).toHaveLength(9);
    expect(requests().at(-1)).toEqual({ ...newFilters, page: 1, q: '新草稿' });
  });

  it('连续输入只提交最后一个关键词，重复相同词不触发读取', async () => {
    const { search, requests } = await view();
    await search.setValue('first');
    await vi.advanceTimersByTimeAsync(200);
    await search.setValue('second');
    await vi.advanceTimersByTimeAsync(200);
    await search.setValue('  User@Example.Test  ');
    await vi.advanceTimersByTimeAsync(259);
    expect(requests()).toEqual([{ ...filters, page: 1 }]);
    await vi.advanceTimersByTimeAsync(1);
    await search.setValue('User@Example.Test');
    await search.trigger('keydown', { key: 'Enter' });
    await vi.advanceTimersByTimeAsync(300);
    expect(requests()).toEqual([
      { ...filters, page: 1 },
      { ...filters, page: 1, q: 'User@Example.Test' },
    ]);
  });

  it.each(['#9007199254740999', '000123'])('账号 ID 条件 %s 保留原样交给 API', async (value) => {
    const { search, requests } = await view();
    await search.setValue(`  ${value}  `);
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    expect(requests().at(-1)).toEqual({ ...filters, page: 1, q: value });
  });
});

describe('候选弹窗越界补读', () => {
  it.each([
    { nextTotal: 34, remainingLabel: '有效页@example.test', finalPage: 2, finalPageCount: 2 },
    { nextTotal: 12, remainingLabel: undefined, finalPage: 1, finalPageCount: 1 },
  ])('第 3 页缩至第 2 页后只补读一次，最终停在第 $finalPage 页', async (fixture) => {
    const { wrapper, button, search, list, requests } = await view();
    await search.setValue('筛选词');
    await vi.advanceTimersByTimeAsync(260);
    await wrapper.get('.tm-candidate-row input').setValue(true);
    await button('下一页').trigger('click');
    await flushPromises();
    const before = requests().length;
    const correction = deferred<ReturnType<typeof response>>();
    list
      .mockResolvedValueOnce(response(3, 35, '无效第3页@example.test'))
      .mockReturnValueOnce(correction.promise);
    await button('下一页').trigger('click');
    await flushPromises();
    expect(requests().slice(before)).toEqual([
      { ...filters, page: 3, q: '筛选词' },
      { ...filters, page: 2, q: '筛选词' },
    ]);
    expect(wrapper.get('.tm-candidate-list').attributes('aria-busy')).toBe('true');
    expect(wrapper.text()).not.toContain('无效第3页@example.test');

    correction.resolve(response(2, fixture.nextTotal, fixture.remainingLabel ?? '无效第2页@example.test'));
    await flushPromises();
    expect(requests()).toHaveLength(before + 2);
    expect(wrapper.get('.tm-candidate-list').attributes('aria-busy')).toBe('false');
    expect(wrapper.text()).toContain(
      `共 ${fixture.nextTotal} 条候选 · 第 ${fixture.finalPage} / ${fixture.finalPageCount} 页`,
    );
    if (fixture.remainingLabel) expect(wrapper.text()).toContain(fixture.remainingLabel);
    else {
      expect(wrapper.text()).not.toContain('无效第2页@example.test');
      expect(wrapper.text()).toContain('列表结果已变化，请刷新');
    }
    await button('下一步：本地预览与席位核对').trigger('click');
    expect(wrapper.emitted('confirmCandidates')).toEqual([
      [
        {
          accountIds: ['101'],
          expectedEmails: { '101': 'page-1@example.test' },
        },
      ],
    ]);
  });
});
