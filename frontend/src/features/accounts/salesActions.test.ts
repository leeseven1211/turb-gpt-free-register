import { describe, expect, it, vi } from 'vitest';
import { addSelectedAccountsToSales } from './salesActions';
import type { AccountActionContext } from './useAccounts';

function setup(result: unknown) {
  const selected = new Set(['7', '11', '13', '17', '23', '50']);
  const context = {
    accountIds: ['7', '11', '13', '17', '23'],
    expectedEmails: {},
    querySnapshot: { archived: '0' },
    archived: '0',
    rowHints: [],
  } as unknown as AccountActionContext;
  const request = vi.fn(async (_path: string, _options?: RequestInit) => result),
    openSales = vi.fn(async () => {}),
    notify = vi.fn();
  return {
    selected,
    api: request,
    openSales,
    notify,
    invoke: () =>
      addSelectedAccountsToSales(context, {
        request,
        notify,
        removeAcknowledgedSelection: (ids) => ids.forEach((id) => selected.delete(id)),
        openSales,
      }),
  };
}

describe('加入贩卖区后的账号选择', () => {
  it('只移除本次本地来源成功账号，保留失败、未确认和其他选中账号', async () => {
    const f = setup({
      ok: true,
      total: 7,
      success_count: 5,
      failed_count: 2,
      items: [
        { id: 101, account_id: 7, status: 'for_sale', error_code: '', message: '' },
        {
          id: 102,
          account_id: 11,
          status: 'failed',
          error_code: 'sales_source_unavailable',
          message: '来源读取失败',
        },
        { id: 103, account_id: 13, status: 'listed', error_code: '', message: '' },
        { id: 104, account_id: 17, status: 'sold', error_code: '', message: '' },
        {
          id: 105,
          account_id: 23,
          status: 'for_sale',
          error_code: 'sales_request_failed',
          message: '写入失败',
        },
        { id: 106, account_id: 50, status: 'for_sale', error_code: '', message: '' },
        { id: 11, status: 'for_sale', error_code: '', message: '' },
      ],
    });
    await f.invoke();
    expect(JSON.parse(String(f.api.mock.calls[0]?.[1]?.body))).toEqual({
      source_id: 'local',
      account_ids: [7, 11, 13, 17, 23],
    });
    expect([...f.selected]).toEqual(['11', '23', '50']);
    expect(f.openSales).toHaveBeenCalledTimes(1);
  });

  it('没有成功回执时保留全部选择，仍沿用贩卖区跳转与刷新', async () => {
    const f = setup({
      ok: true,
      total: 1,
      success_count: 0,
      failed_count: 1,
      items: [
        {
          id: 7,
          account_id: 7,
          status: 'failed',
          error_code: 'sales_source_unavailable',
          message: '来源读取失败',
        },
      ],
    });
    await f.invoke();
    expect([...f.selected]).toEqual(['7', '11', '13', '17', '23', '50']);
    expect(f.openSales).toHaveBeenCalledTimes(1);
  });

  it('无效回执不会清理选择或切换页面', async () => {
    const f = setup({ ok: true, success_count: 1, items: null });
    await expect(f.invoke()).rejects.toThrow('加入贩卖区的回执无效');
    expect([...f.selected]).toEqual(['7', '11', '13', '17', '23', '50']);
    expect(f.openSales).not.toHaveBeenCalled();
  });
});
