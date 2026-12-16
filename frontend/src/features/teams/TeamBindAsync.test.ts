// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { flushPromises } from '@vue/test-utils';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import type { TeamDTO } from './contracts';
import {
  registerTeamBindTestHooks,
  nextManagerId,
  team,
  apiFor,
  bind,
  submitButton,
  probeAccount,
  deferred,
  boundReceipt,
} from '../../../tests/support/teams/teamBindTestFixtures';

registerTeamBindTestHooks();

describe('绑定弹窗异步回包归属', () => {
  it.each(['成功', '失败'] as const)('重新打开后旧绑定%s不影响新提交', async (result) => {
    const old = deferred<Awaited<ReturnType<TeamsApi['createTeam']>>>();
    const current = deferred<Awaited<ReturnType<TeamsApi['createTeam']>>>();
    const api = apiFor();
    vi.mocked(api.createTeam).mockReturnValueOnce(old.promise).mockReturnValueOnce(current.promise);
    const wrapper = bind(api);
    await probeAccount(wrapper);
    await submitButton(wrapper).trigger('click');
    await wrapper.setProps({ open: false });
    await wrapper.setProps({ open: true });
    await probeAccount(wrapper);
    expect(wrapper.get('.tm-dialog__foot .tm-btn--primary').attributes('disabled')).toBeUndefined();
    await submitButton(wrapper).trigger('click');
    expect(api.createTeam).toHaveBeenCalledTimes(2);
    if (result === '成功') old.resolve(boundReceipt());
    else old.reject(new TeamApiError('旧探测已过期', 410, { code: 'team_probe_expired' }));
    await flushPromises();
    expect(wrapper.emitted('bound')).toBeUndefined();
    expect(wrapper.emitted('notify')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
    expect(wrapper.text()).not.toContain('旧探测已过期');
    expect(wrapper.text()).not.toContain('核验结果已过期');
    expect(wrapper.get('.tm-dialog__foot .tm-btn--primary').attributes('disabled')).toBeDefined();
    expect(wrapper.find('dialog').attributes('aria-busy')).toBe('true');
    current.resolve(boundReceipt());
    await flushPromises();
    expect(wrapper.emitted('bound')).toEqual([[team]]);
    expect(wrapper.emitted('close')).toHaveLength(1);
  });

  it('保持打开时更换 Team 作废旧母号更新回包和旧探测结果', async () => {
    const old = deferred<Awaited<ReturnType<TeamsApi['updateTeam']>>>();
    const nextTeam: TeamDTO = {
      ...team,
      id: '9007199254741001',
      workspace_id: 'workspace-next',
      name: '新目标团队',
      display_name: '新目标团队',
    };
    const api = apiFor(nextManagerId);
    vi.mocked(api.updateTeam).mockReturnValueOnce(old.promise);
    const wrapper = bind(api, 'change_manager');
    await probeAccount(wrapper, 1);
    await submitButton(wrapper, '确认更换母号').trigger('click');
    await wrapper.setProps({ team: nextTeam });
    expect(wrapper.text()).toContain('新目标团队');
    expect(wrapper.findAll('.tm-workspace-option')).toHaveLength(0);
    old.resolve({ team });
    await flushPromises();
    expect(wrapper.emitted('managerUpdated')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
    expect(wrapper.emitted('notify')).toBeUndefined();
    expect(wrapper.get('.tm-dialog__foot .tm-btn--primary').attributes('disabled')).toBeDefined();
  });

  it('保持打开时由绑定切为换母号会清除旧模式的探测', async () => {
    const api = apiFor();
    const wrapper = bind(api);
    await probeAccount(wrapper);
    expect(wrapper.findAll('.tm-workspace-option')).toHaveLength(1);
    await wrapper.setProps({ mode: 'change_manager', team });
    expect(wrapper.findAll('.tm-workspace-option')).toHaveLength(0);
    expect(wrapper.get('.tm-dialog__foot .tm-btn--primary').attributes('disabled')).toBeDefined();
  });

  it('更换 Team 后已中止的探测即使返回也不覆盖新目标', async () => {
    const old = deferred<Awaited<ReturnType<TeamsApi['getBindingProbe']>>>();
    const api = apiFor(nextManagerId);
    const oldProbe = await api.getBindingProbe('31');
    vi.mocked(api.getBindingProbe).mockReturnValueOnce(old.promise);
    const wrapper = bind(api, 'change_manager');
    await probeAccount(wrapper, 1);
    await wrapper.setProps({ team: { ...team, id: '9007199254741001', workspace_id: 'workspace-next' } });
    const signal = vi.mocked(api.getBindingProbe).mock.calls[1]?.[1];
    expect(signal?.aborted).toBe(true);
    old.resolve(oldProbe);
    await flushPromises();
    expect(wrapper.findAll('.tm-workspace-option')).toHaveLength(0);
    expect(wrapper.find('dialog').attributes('aria-busy')).toBe('false');
  });

  it('仅临时隐藏时保留同一会话的失败结果，回包不重新打开弹窗', async () => {
    const pending = deferred<Awaited<ReturnType<TeamsApi['createTeam']>>>();
    const api = apiFor();
    vi.mocked(api.createTeam).mockReturnValueOnce(pending.promise);
    const wrapper = bind(api);
    await probeAccount(wrapper);
    await submitButton(wrapper).trigger('click');
    await wrapper.setProps({ visible: false });
    pending.reject(new Error('绑定证据已改变'));
    await flushPromises();
    expect(wrapper.find('dialog').attributes('open')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
    await wrapper.setProps({ visible: true });
    expect(wrapper.text()).toContain('绑定证据已改变');
  });

  it('卸载后绑定成功不再派发导航或通知事件', async () => {
    const pending = deferred<Awaited<ReturnType<TeamsApi['createTeam']>>>();
    const api = apiFor();
    vi.mocked(api.createTeam).mockReturnValueOnce(pending.promise);
    const wrapper = bind(api);
    await probeAccount(wrapper);
    await submitButton(wrapper).trigger('click');
    wrapper.unmount();
    pending.resolve(boundReceipt());
    await flushPromises();
    expect(wrapper.emitted('bound')).toBeUndefined();
    expect(wrapper.emitted('notify')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
  });
});
