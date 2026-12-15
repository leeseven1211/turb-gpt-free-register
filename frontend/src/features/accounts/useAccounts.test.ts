// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { accountRow as row } from '../../../tests/support/accounts/uiTestSupport';
import { listResult, settle, setup } from '../../../tests/support/accounts/accountsControllerTestSupport';

describe('Accounts owner 分页和选择身份', () => {
  it('初次显示只读第 1 页的 20 条，重复显示不重复读，也不隐式取详情', async () => {
    const h = setup();
    await h.owner.refresh();
    await settle();
    expect(h.listCalls).toHaveLength(0);
    h.owner.setVisible(true);
    h.owner.setVisible(true);
    await settle();
    expect(h.listCalls).toHaveLength(1);
    expect(h.listCalls[0]!.params).toMatchObject({ page: '1', page_size: '20', archived: '0' });
    expect(h.listCalls[0]!.params).not.toHaveProperty('limit');
    expect(h.owner.page.value).toBe(1);
    expect(h.owner.size.value).toBe(20);
    expect(h.detailsCalls).toHaveLength(0);
  });

  it('同条件翻页和改每页条数复用短期筛选统计，数据行和总数仍实时获取', async () => {
    const h = setup();
    const sampleFacets = { source: [{ value: 'outlook', count: 60 }] };
    h.handlers.list = async (call) =>
      listResult(call.page === 1 ? [row(1)] : [row(2)], {
        total: call.page === 1 ? 60 : 59,
        page: call.page,
        size: call.size,
        facets: call.includeFacets ? sampleFacets : {},
      });
    h.owner.setVisible(true);
    await settle();
    expect(h.listCalls.at(-1)?.includeFacets).toBe(true);
    h.owner.setPage(2);
    await settle();
    expect(h.listCalls.at(-1)?.includeFacets).toBe(false);
    expect(h.owner.items.value[0]?.id).toBe(2);
    expect(h.owner.total.value).toBe(59);
    expect(h.owner.facets.value).toEqual(sampleFacets);
    h.owner.setSize(30);
    await settle();
    expect(h.listCalls.at(-1)).toMatchObject({ page: 1, size: 30, includeFacets: false });
    vi.setSystemTime(Date.now() + 30001);
    h.owner.setPage(2);
    await settle();
    expect(h.listCalls.at(-1)?.includeFacets).toBe(true);
    await h.owner.refresh();
    expect(h.listCalls.at(-1)?.includeFacets).toBe(true);
    h.owner.setViewScope('archived');
    await settle();
    expect(h.listCalls.at(-1)?.includeFacets).toBe(true);
  });

  it('页选只改变当前页，跨页选择经刷新和 size 变更保留', async () => {
    const h = setup();
    h.handlers.list = async (call) =>
      listResult(call.page === 1 ? [row(1), row(2)] : [row(11), row(12)], {
        page: call.page,
        size: call.size,
        total: 60,
      });
    h.owner.setVisible(true);
    await settle();
    h.owner.togglePage(true);
    expect(h.owner.pageSelected.value).toBe(true);
    expect(h.owner.pageIndeterminate.value).toBe(false);
    h.owner.setPage(2);
    await settle();
    h.owner.togglePage(true);
    h.owner.toggle('11', false);
    expect(h.owner.pageSelected.value).toBe(false);
    expect(h.owner.pageIndeterminate.value).toBe(true);
    expect([...h.owner.selected.value].sort()).toEqual(['1', '12', '2']);
    h.owner.togglePage(false);
    expect([...h.owner.selected.value].sort()).toEqual(['1', '2']);
    await h.owner.refresh();
    expect([...h.owner.selected.value].sort()).toEqual(['1', '2']);
    h.owner.setSize(30);
    await settle();
    expect(h.owner.page.value).toBe(1);
    expect(h.owner.size.value).toBe(30);
    expect([...h.owner.selected.value].sort()).toEqual(['1', '2']);
    expect(h.owner.getAccountSelectionSnapshot({ requireEmails: true }).expectedEmails).toEqual({
      '1': 'account-1@example.test',
      '2': 'account-2@example.test',
    });
  });

  it('快照优先当前页最新邮箱，离页保留选中时邮箱，确认期间变化不能改动快照', async () => {
    const h = setup();
    let currentEmail = 'selected@example.test';
    h.handlers.list = async (call) =>
      listResult(call.page === 1 ? [row(1, { email: currentEmail })] : [row(11)], {
        page: call.page,
        size: call.size,
        total: 21,
      });
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    h.owner.setPage(2);
    await settle();
    h.owner.toggle('11', true);
    expect(h.owner.getAccountSelectionSnapshot({ requireEmails: true }).expectedEmails).toEqual({
      '1': 'selected@example.test',
      '11': 'account-11@example.test',
    });
    h.owner.setPage(1);
    await settle();
    currentEmail = 'latest@example.test';
    await h.owner.refresh();
    const snapshot = h.owner.getAccountSelectionSnapshot({ requireEmails: true });
    expect(snapshot.ids).toEqual(['1', '11']);
    expect(snapshot.expectedEmails).toEqual({ '1': 'latest@example.test', '11': 'account-11@example.test' });
    expect(snapshot.source).toBe('accounts');
    expect(Object.isFrozen(snapshot)).toBe(true);
    expect(Object.isFrozen(snapshot.ids)).toBe(true);
    expect(Object.isFrozen(snapshot.expectedEmails)).toBe(true);
    expect(Object.isFrozen(snapshot.query)).toBe(true);
    expect(Object.isFrozen(snapshot.query.filters)).toBe(true);
    expect(Object.isFrozen(snapshot.query.plan)).toBe(true);
    expect(Object.isFrozen(snapshot.query.filters.source)).toBe(true);
    h.owner.setPage(2);
    await settle();
    h.owner.clearSelection();
    h.owner.commitQuery(h.adapter.normalize({ q: 'name:changed', filters: { email: 'new@example.test' } }));
    await settle();
    currentEmail = 'rebound@example.test';
    expect(snapshot.ids).toEqual(['1', '11']);
    expect(snapshot.expectedEmails).toEqual({ '1': 'latest@example.test', '11': 'account-11@example.test' });
    expect(snapshot.query.q).toBe('');
    expect(snapshot.query.filters.email).toBe('');
  });

  it('清选及确认移除同时删除邮箱记忆，单行动作仍可从当前页建立邮箱快照', async () => {
    const h = setup();
    h.handlers.list = async (call) =>
      listResult(call.page === 1 ? [row(1), row(2)] : [row(11)], { page: call.page, total: 21 });
    h.owner.setVisible(true);
    await settle();
    h.owner.togglePage(true);
    const single = h.owner.getAccountSelectionSnapshot({ ids: ['2'], requireEmails: true });
    expect(single.ids).toEqual(['2']);
    expect(single.expectedEmails).toEqual({ '2': 'account-2@example.test' });
    h.owner.removeAcknowledgedSelection(['1']);
    h.owner.setPage(2);
    await settle();
    expect([...h.owner.selected.value]).toEqual(['2']);
    expect(() => h.owner.getAccountSelectionSnapshot({ ids: ['1'], requireEmails: true })).toThrow();
    h.owner.clearSelection();
    expect(h.owner.selectedEmails.value).toEqual({});
    expect(h.owner.getAccountSelectionSnapshot().expectedEmails).toEqual({});
    expect(() => h.owner.getAccountSelectionSnapshot({ ids: ['2'], requireEmails: true })).toThrow();
  });

  it('邮箱动作缺少映射或超过 500 个唯一 ID 时在读取外部动作前失败', async () => {
    const h = setup();
    h.handlers.list = async () => listResult([row(1, { email: null })]);
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    expect(() => h.owner.getAccountSelectionSnapshot({ requireEmails: true })).toThrow();
    expect(() =>
      h.owner.getAccountSelectionSnapshot({
        ids: Array.from({ length: 501 }, (_, index) => String(index + 1)),
        requireEmails: true,
      }),
    ).toThrow(/500/);
    expect(h.detailsCalls).toHaveLength(0);
  });

  it.each([null, ''])('当前页邮箱已清为 %s 时不回退选中时旧邮箱', async (email) => {
    const h = setup();
    let currentEmail: string | null = 'old@example.test';
    h.handlers.list = async () => listResult([row(1, { email: currentEmail })]);
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    const frozen = h.owner.getAccountSelectionSnapshot({ requireEmails: true });
    currentEmail = email;
    await h.owner.refresh();
    expect(() => h.owner.getAccountSelectionSnapshot({ requireEmails: true })).toThrow();
    expect(() => h.owner.getAccountSelectionSnapshot({ ids: ['1'], requireEmails: true })).toThrow();
    expect(frozen.expectedEmails).toEqual({ '1': 'old@example.test' });
  });

  it('动作 context 是独立冻结数据，后续列表更新不改账号和公开 rowHints', async () => {
    const h = setup();
    h.owner.setVisible(true);
    await settle();
    h.owner.toggle('1', true);
    const context = h.owner.getActionContext({ requireEmails: true });
    expect(context.accountIds).toEqual(['1']);
    expect(context.expectedEmails).toEqual({ '1': 'account-1@example.test' });
    expect(context.querySnapshot.q).toBe('');
    expect(context.archived).toBe('0');
    expect(context.rowHints[0]?.id).toBe(1);
    expect(Object.isFrozen(context)).toBe(true);
    expect(Object.isFrozen(context.rowHints)).toBe(true);
    expect(Object.isFrozen(context.rowHints[0])).toBe(true);
    expect(context.rowHints[0]).not.toBe(h.owner.items.value[0]);
    h.handlers.list = async () => listResult([row(1, { email: 'rebound@example.test' })]);
    await h.owner.refresh();
    expect(context.rowHints[0]?.email).toBe('account-1@example.test');
    expect(context.expectedEmails).toEqual({ '1': 'account-1@example.test' });
  });
});
