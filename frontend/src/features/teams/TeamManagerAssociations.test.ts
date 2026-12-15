// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { flushPromises } from '@vue/test-utils';
import type { TeamDTO } from './contracts';
import {
  registerTeamBindTestHooks,
  team,
  apiFor,
  bind,
  submitButton,
  probeAccount,
  deferred,
  TeamPage,
  managerTeamPage,
} from '../../../tests/support/teams/teamBindTestFixtures';

registerTeamBindTestHooks();

describe('绑定弹窗区分本地管理母号与已确认成员', () => {
  it('首次同步前空成员关系仍显示母号关联，搜索与临时隐藏复用已完成索引', async () => {
    const api = apiFor();
    vi.mocked(api.list).mockResolvedValue(managerTeamPage([{ ...team, display_name: '尚未同步的 Team3' }]));
    const wrapper = bind(api);
    await flushPromises();
    const row = wrapper.findAll('.tm-candidate-row')[0]!;
    expect(row.text()).toContain('本地管理母号：');
    expect(row.text()).toContain('尚未同步的 Team3');
    expect(row.text()).not.toContain('已关联 Team：');
    expect(row.text()).not.toContain('已入组');
    expect(api.list).toHaveBeenCalledWith(
      { page: 1, page_size: 100, include_facets: '0' },
      expect.any(AbortSignal),
    );
    const search = wrapper.get('input[aria-label="搜索管理母号"]');
    await search.setValue('first');
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    await wrapper.setProps({ visible: false });
    await wrapper.setProps({ visible: true });
    await flushPromises();
    expect(api.list).toHaveBeenCalledTimes(1);
    expect(wrapper.findAll('.tm-candidate-row')[0]!.text()).toContain('尚未同步的 Team3');
  });

  it('按服务端实际页大小遍历，在后页找到母号关联', async () => {
    const api = apiFor();
    const unrelated = Array.from({ length: 20 }, (_, index): TeamDTO => ({
      ...team,
      id: String(1000 + index),
      manager_account: { id: '999', email: null, archived: false },
    }));
    const list = vi.mocked(api.list);
    list
      .mockResolvedValueOnce({ ...managerTeamPage(unrelated, 1, 21), page_size: 20 })
      .mockResolvedValueOnce({
        ...managerTeamPage([{ ...team, display_name: '第二页母号 Team' }], 2, 21),
        page_size: 20,
      });
    const wrapper = bind(api);
    await flushPromises();
    const signal = list.mock.calls[0]?.[1];
    expect(list.mock.calls).toEqual(
      [1, 2].map((page) => [{ page, page_size: 100, include_facets: '0' }, signal]),
    );
    expect(list.mock.calls[1]?.[1]).toBe(signal);
    expect(wrapper.findAll('.tm-candidate-row')[0]!.text()).toContain('第二页母号 Team');
  });

  it.each(['成功', '失败'] as const)('旧会话关联读取%s不覆盖新会话索引或清除读取状态', async (result) => {
    const old = deferred<TeamPage>(),
      current = deferred<TeamPage>();
    const api = apiFor();
    vi.mocked(api.list).mockReturnValueOnce(old.promise).mockReturnValueOnce(current.promise);
    const wrapper = bind(api);
    await flushPromises();
    await wrapper.setProps({ open: false });
    await wrapper.setProps({ open: true });
    await flushPromises();
    expect(api.list).toHaveBeenCalledTimes(2);
    expect(vi.mocked(api.list).mock.calls[0]?.[1]?.aborted).toBe(true);
    if (result === '成功') old.resolve(managerTeamPage([{ ...team, display_name: '旧会话关联' }]));
    else old.reject(new Error('旧会话关联读取失败'));
    await flushPromises();
    expect(wrapper.text()).not.toContain('旧会话关联');
    expect(wrapper.text()).toContain('正在读取本地管理母号关联');
    current.resolve(managerTeamPage([{ ...team, display_name: '当前会话关联' }]));
    await flushPromises();
    expect(wrapper.findAll('.tm-candidate-row')[0]!.text()).toContain('当前会话关联');
    expect(wrapper.text()).not.toContain('正在读取本地管理母号关联');
  });

  it('隐藏时中止未完成读取，返回后重读且忽略旧回包', async () => {
    const old = deferred<TeamPage>(),
      current = deferred<TeamPage>();
    const api = apiFor();
    vi.mocked(api.list).mockReturnValueOnce(old.promise).mockReturnValueOnce(current.promise);
    const wrapper = bind(api);
    await flushPromises();
    await wrapper.setProps({ visible: false });
    expect(vi.mocked(api.list).mock.calls[0]?.[1]?.aborted).toBe(true);
    await wrapper.setProps({ visible: true });
    expect(api.list).toHaveBeenCalledTimes(2);
    old.resolve(managerTeamPage([{ ...team, display_name: '隐藏前关联' }]));
    await flushPromises();
    expect(wrapper.text()).not.toContain('隐藏前关联');
    expect(wrapper.text()).toContain('正在读取本地管理母号关联');
    current.resolve(managerTeamPage([{ ...team, display_name: '恢复后关联' }]));
    await flushPromises();
    expect(wrapper.text()).toContain('恢复后关联');
  });

  it('后页读取失败独立报错，不把部分结果当完整关联且不阻断探测绑定', async () => {
    const api = apiFor();
    const partial = Array.from({ length: 100 }, (_, index): TeamDTO => ({
      ...team,
      id: String(1000 + index),
    }));
    vi.mocked(api.list)
      .mockResolvedValueOnce(managerTeamPage(partial, 1, 101))
      .mockRejectedValueOnce(new Error('关联后页暂不可读'));
    const wrapper = bind(api);
    await flushPromises();
    expect(wrapper.text()).toContain('读取本地管理母号关联失败');
    expect(wrapper.text()).toContain('关联后页暂不可读');
    expect(wrapper.findAll('.tm-candidate-row')[0]!.text()).not.toContain('本地管理母号：');
    await probeAccount(wrapper);
    expect(submitButton(wrapper).attributes('disabled')).toBeUndefined();
    await submitButton(wrapper).trigger('click');
    await flushPromises();
    expect(wrapper.emitted('bound')).toEqual([[team]]);
  });

  it.each(['更换目标', '卸载'] as const)('%s会中止独立的管理母号关联读取', async (action) => {
    const pending = deferred<TeamPage>();
    const api = apiFor();
    vi.mocked(api.list).mockReturnValueOnce(pending.promise);
    const wrapper = bind(api);
    await flushPromises();
    const signal = vi.mocked(api.list).mock.calls[0]?.[1];
    if (action === '更换目标') await wrapper.setProps({ mode: 'change_manager', team });
    else wrapper.unmount();
    expect(signal?.aborted).toBe(true);
    pending.resolve(managerTeamPage([]));
    await flushPromises();
  });
});
