// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { ApiError } from '../../api/client';
import type { AccountSearchTerm, AccountsListResponse } from '../../api/accounts';
import { accountRow as row, deferred } from '../../../tests/support/accounts/uiTestSupport';
import {
  listResult,
  settle,
  setup,
  statusResult,
  statusRow,
} from '../../../tests/support/accounts/accountsControllerTestSupport';

describe('Accounts owner 查询与列表竞态', () => {
  it.each([
    ['q', { q: '备注:"a/b 待整理"' }],
    ['id', { filters: { id: '#1,11' } }],
    ['email/name', { filters: { email: '姓名,别名+mail@example.test' } }],
    ['enum', { filters: { source: ['future_source'] } }],
    ['plan', { plan: ['plus'] }],
    ['date', { date_from: '2026-11-01', date_to: '2026-11-15' }],
    ['archived', { archived: 'only' }],
  ])('提交 %s 清空跨页 ID 和邮箱并回第一页', async (_name, raw) => {
    const h = setup();
    h.handlers.list = async (call) => listResult([row(call.page)], { total: 100, page: call.page });
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    h.owner.setPage(2);
    await settle();
    h.owner.toggle('2', true);
    h.owner.commitQuery(h.adapter.normalize(raw as object));
    await settle();
    expect(h.owner.page.value).toBe(1);
    expect(h.owner.selected.value.size).toBe(0);
    expect(h.owner.selectedEmails.value).toEqual({});
    expect(h.listCalls.at(-1)!.page).toBe(1);
  });

  it('跨视图的套餐列条件不会遮住 Plus 账号，清筛和轮询均沿用该菜单范围', async () => {
    const h = setup();
    h.owner.setViewScope('active');
    h.owner.updateQuery({ plan: ['free'] });
    h.owner.setVisible(true);
    await settle();
    expect(h.listCalls.at(-1)!.params).toMatchObject({
      team_scope: 'non_team',
      archived: '0',
      plus_scope: 'non_plus',
      plan: 'free',
    });
    h.owner.setViewScope('plus');
    await settle();
    expect(h.listCalls.at(-1)!.params).toMatchObject({ archived: '0', plus_scope: 'plus', plan: '' });
    h.owner.updateQuery({ q: '姓名:Li' });
    h.owner.resetFilters();
    await settle();
    expect(h.owner.getActionContext().querySnapshot).toMatchObject({
      archived: '0',
      team_scope: 'all',
      plus_scope: 'plus',
      q: '',
    });
    h.handlers.statuses = async () => statusResult([statusRow(2)]);
    h.handlers.list = async () => listResult([row(2)]);
    await h.owner.pollStatuses();
    expect(h.statusCalls.at(-1)!.params).toMatchObject({ archived: '0', plus_scope: 'plus' });
    expect(h.owner.items.value.map((item) => item.id)).toEqual([2]);
    h.owner.updateQuery({ plan: ['plus'] });
    h.owner.setViewScope('archived');
    await settle();
    expect(h.listCalls.at(-1)!.params).toMatchObject({ archived: 'only', plan: '' });
    expect(h.listCalls.at(-1)!.params).not.toHaveProperty('plus_scope');
    expect(h.listCalls.at(-1)!.params).not.toHaveProperty('team_scope');
    h.owner.setViewScope('team');
    await settle();
    expect(h.listCalls.at(-1)!.params).toMatchObject({ archived: '0', team_scope: 'team' });
    expect(h.listCalls.at(-1)!.params).not.toHaveProperty('plus_scope');
  });

  it('归档、清全部和零计数未知枚举保留准确查询范围', async () => {
    const h = setup();
    h.handlers.list = async () =>
      listResult([], { total: 0, facets: { source: [{ value: 'known', count: 2 }] } });
    h.owner.setViewScope('archived');
    h.owner.updateFilters({ source: ['future_source'] });
    h.owner.setVisible(true);
    await settle();
    expect(h.owner.facets.value.source).toContainEqual({ value: 'future_source', count: 0 });
    expect(h.owner.query.value.filters.source).toEqual(['future_source']);
    expect(h.owner.total.value).toBe(0);
    expect(h.owner.pages.value).toBe(1);
    h.owner.resetFilters();
    await settle();
    expect(h.listCalls.at(-1)!.params.archived).toBe('only');
    expect(h.owner.query.value.filters.source).toEqual([]);
    expect(h.owner.selected.value.size).toBe(0);
  });

  it('中文 IME 只在 compositionend 后防抖，Enter 立即提交，clear 清除已提交 q', async () => {
    const h = setup();
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    h.owner.compositionStart();
    h.owner.setSearchDraft('邮');
    await vi.advanceTimersByTimeAsync(500);
    expect(h.listCalls).toHaveLength(1);
    expect(h.owner.query.value.q).toBe('');
    expect([...h.owner.selected.value]).toEqual(['1']);
    h.owner.compositionEnd('邮箱:测试');
    await vi.advanceTimersByTimeAsync(249);
    expect(h.listCalls).toHaveLength(1);
    await vi.advanceTimersByTimeAsync(1);
    await settle();
    expect(h.listCalls).toHaveLength(2);
    expect(h.listCalls[1]!.params.q).toBe('邮箱:测试');
    expect(h.owner.selected.value.size).toBe(0);
    h.owner.setSearchDraft('备注:"next/value"');
    h.owner.submitSearch();
    await settle();
    expect(h.listCalls.at(-1)!.params.q).toBe('备注:"next/value"');
    const count = h.listCalls.length;
    await vi.advanceTimersByTimeAsync(250);
    expect(h.listCalls).toHaveLength(count);
    h.owner.clearSearch();
    await settle();
    expect(h.owner.query.value.q).toBe('');
    expect(h.owner.draftSearch.value).toBe('');
  });

  it('删除 chip 原样采用服务端 query_without，保留引号内空格和斜杠', async () => {
    const h = setup();
    const term: AccountSearchTerm = {
      field: 'plan',
      label: '套餐',
      value: 'plus',
      display_value: 'Plus',
      query_without: '备注:"a/b 待整理" 姓名:"Li Hong"',
    };
    h.handlers.list = async () => listResult([row(1)], { terms: [term] });
    h.owner.commitQuery(h.adapter.normalize({ q: '套餐:plus 备注:"a/b 待整理" 姓名:"Li Hong"' }));
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    h.owner.removeSearchTerm(h.owner.searchTerms.value[0]!);
    await settle();
    expect(h.listCalls.at(-1)!.params.q).toBe('备注:"a/b 待整理" 姓名:"Li Hong"');
    expect(h.owner.selected.value.size).toBe(0);
  });

  it('A 迟到成功不能清 B 的 loading，也不能替换 B 的 rows/facets/terms/total', async () => {
    const h = setup();
    const old = deferred<AccountsListResponse>();
    const fresh = deferred<AccountsListResponse>();
    h.handlers.list = (call) => (call.query.q === 'fresh' ? fresh.promise : old.promise);
    h.owner.setVisible(true);
    await settle();
    h.owner.commitQuery(h.adapter.normalize({ q: 'fresh' }));
    await settle();
    expect(h.listCalls[0]!.signal?.aborted).toBe(true);
    expect(h.owner.loading.value).toBe(true);
    old.resolve(listResult([row(99)], { total: 99, facets: { plan: [{ value: 'wrong', count: 99 }] } }));
    await settle();
    expect(h.owner.items.value).toEqual([]);
    expect(h.owner.loading.value).toBe(true);
    const term: AccountSearchTerm = {
      field: 'name',
      label: '姓名',
      value: 'fresh',
      display_value: 'fresh',
      query_without: '',
    };
    fresh.resolve(
      listResult([row(2)], { total: 1, facets: { plan: [{ value: 'plus', count: 1 }] }, terms: [term] }),
    );
    await settle();
    expect(h.owner.items.value.map((item) => item.id)).toEqual([2]);
    expect(h.owner.total.value).toBe(1);
    expect(h.owner.facets.value.plan).toEqual([{ value: 'plus', count: 1 }]);
    expect(h.owner.searchTerms.value).toEqual([term]);
    expect(h.owner.error.value).toBe('');
    expect(h.owner.loading.value).toBe(false);
  });

  it('旧 invalid 错误晚于新成功不能覆盖错误状态或暂停新 q 的轮询', async () => {
    const h = setup();
    const old = deferred<AccountsListResponse>();
    h.handlers.list = (call) => (call.query.q === 'good' ? Promise.resolve(listResult()) : old.promise);
    h.owner.setVisible(true);
    await settle();
    h.owner.updateQuery({ q: 'good' });
    await settle();
    old.reject(new ApiError('旧查询语法错误', 400, 'account_search_invalid'));
    await settle();
    expect(h.owner.items.value.map((item) => item.id)).toEqual([1, 2]);
    expect(h.owner.error.value).toBe('');
    expect(h.owner.invalidSearch.value).toBe(false);
    await vi.advanceTimersByTimeAsync(5000);
    expect(h.statusCalls).toHaveLength(1);
    expect(h.statusCalls[0]!.params.q).toBe('good');
  });

  it('当前 invalid 清空数据和分面并停轮询，修正后重新读取和轮询', async () => {
    const h = setup();
    const term: AccountSearchTerm = {
      field: 'name',
      label: '姓名',
      value: 'old',
      display_value: 'old',
      query_without: '',
    };
    h.handlers.list = async (call) => {
      if (call.query.q === 'broken:"') throw new ApiError('引号未闭合', 400, 'account_search_invalid');
      return listResult(undefined, { facets: { plan: [{ value: 'plus', count: 2 }] }, terms: [term] });
    };
    h.owner.setVisible(true);
    await settle();
    h.owner.updateQuery({ q: 'broken:"' });
    await settle();
    expect(h.owner.invalidSearch.value).toBe(true);
    expect(h.owner.error.value).toBe('引号未闭合');
    expect(h.owner.items.value).toEqual([]);
    expect(h.owner.total.value).toBe(0);
    expect(h.owner.searchTerms.value).toEqual([]);
    expect(h.owner.facets.value).toEqual({});
    await vi.advanceTimersByTimeAsync(15000);
    expect(h.statusCalls).toHaveLength(0);
    h.owner.updateQuery({ q: 'fixed' });
    await settle();
    expect(h.owner.invalidSearch.value).toBe(false);
    expect(h.owner.items.value).toHaveLength(2);
    await vi.advanceTimersByTimeAsync(5000);
    expect(h.statusCalls).toHaveLength(1);
    expect(h.statusCalls[0]!.params.q).toBe('fixed');
  });

  it('普通刷新失败保留同查询数据，新查询失败保留数据但 stale 且不能勾选', async () => {
    const h = setup();
    h.owner.setVisible(true);
    await settle();
    h.handlers.list = async () => {
      throw new ApiError('服务暂不可用', 503);
    };
    await h.owner.refresh();
    expect(h.owner.items.value.map((item) => item.id)).toEqual([1, 2]);
    expect(h.owner.error.value).toBe('服务暂不可用');
    expect(h.owner.stale.value).toBe(false);
    h.owner.updateFilters({ email: 'different@example.test' });
    await settle();
    expect(h.owner.items.value.map((item) => item.id)).toEqual([1, 2]);
    expect(h.owner.stale.value).toBe(true);
    expect(() => h.owner.toggle('1', true)).toThrow(/尚未加载/);
    expect(() => h.owner.togglePage(true)).toThrow(/尚未加载/);
    expect(h.owner.selected.value.size).toBe(0);
    h.handlers.list = async () => listResult([row(3)]);
    await h.owner.refresh();
    expect(h.owner.items.value.map((item) => item.id)).toEqual([3]);
    expect(h.owner.stale.value).toBe(false);
    expect(h.owner.error.value).toBe('');
  });

  it('删除导致末页越界只回查最后一页一次，真实 total=0 不用旧 rows 补值', async () => {
    const h = setup();
    h.handlers.list = async (call) => listResult([row(1)], { total: 100, page: call.page });
    h.owner.setVisible(true);
    await settle();
    h.listCalls.length = 0;
    h.handlers.list = async (call) =>
      listResult(call.page === 1 ? [row(2)] : [], { total: 1, page: call.page });
    h.owner.setPage(5);
    await settle();
    expect(h.listCalls.map((call) => call.page)).toEqual([5, 1]);
    expect(h.owner.page.value).toBe(1);
    expect(h.owner.items.value.map((item) => item.id)).toEqual([2]);
    h.handlers.list = async () => listResult([], { total: 0 });
    await h.owner.refresh();
    expect(h.owner.total.value).toBe(0);
    expect(h.owner.pages.value).toBe(1);
    expect(h.owner.items.value).toEqual([]);
  });
  it('分页器同步回首页和修改容量只请求最终页，直接刷新仍可等待', async () => {
    const h = setup();
    h.handlers.list = async (call) =>
      listResult([row(call.page)], { total: 60, page: call.page, size: call.size });
    h.owner.setVisible(true);
    await settle();
    h.owner.setPage(2);
    await settle();
    h.listCalls.length = 0;
    h.owner.setPage(1);
    h.owner.setSize(30);
    await settle();
    expect(h.listCalls.map((call) => [call.page, call.size])).toEqual([[1, 30]]);
    const pending = deferred<AccountsListResponse>();
    h.handlers.list = () => pending.promise;
    let completed = false;
    const refreshing = h.owner.refresh().then(() => {
      completed = true;
    });
    await settle();
    expect(completed).toBe(false);
    pending.resolve(listResult([row(9)], { total: 60, size: 30 }));
    await refreshing;
    expect(h.owner.items.value[0]?.id).toBe(9);
    expect(completed).toBe(true);
  });
});
