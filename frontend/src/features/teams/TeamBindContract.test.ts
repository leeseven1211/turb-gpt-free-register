// @vitest-environment jsdom
import { describe, expect, it } from 'vitest';
import { flushPromises, mount } from '@vue/test-utils';
import TeamEditModal from './TeamEditModal.vue';
import {
  registerTeamBindTestHooks,
  managerId,
  nextManagerId,
  team,
  workspace,
  apiFor,
  mounted,
  bind,
  submitButton,
  probeAccount,
} from '../../../tests/support/teams/teamBindTestFixtures';

registerTeamBindTestHooks();

describe('绑定与编辑弹窗使用真实后端契约', () => {
  it('按 workspace_type 与管理证据单选，并提交整数探测修订', async () => {
    const api = apiFor();
    const wrapper = bind(api);
    await probeAccount(wrapper);
    expect(wrapper.text()).toContain('团队 workspace-fixed');
    expect(submitButton(wrapper).attributes('disabled')).toBeUndefined();
    await submitButton(wrapper).trigger('click');
    await flushPromises();
    expect(api.createTeam).toHaveBeenCalledWith({
      manager_account_id: managerId,
      workspace_id: 'workspace-fixed',
      probe_id: '31',
      probe_revision: 7,
      display_name: null,
      planned_member_limit: null,
    });
  });

  it('切换所选母号立即作废旧账号的探测结果', async () => {
    const api = apiFor();
    const wrapper = bind(api);
    await probeAccount(wrapper);
    expect(wrapper.text()).toContain('团队 workspace-fixed');
    await wrapper.findAll('.tm-candidate-row')[1]!.trigger('click');
    expect(wrapper.text()).not.toContain('团队 workspace-fixed');
    expect(submitButton(wrapper).attributes('disabled')).toBeDefined();
    await submitButton(wrapper).trigger('click');
    expect(api.createTeam).not.toHaveBeenCalled();
  });

  it('更换母号只允许原工作区，忽略其他工作区建议', async () => {
    const api = apiFor(nextManagerId, {
      workspaces: [workspace('workspace-other'), workspace()],
      suggested_workspace_id: 'workspace-other',
    });
    const wrapper = bind(api, 'change_manager');
    await probeAccount(wrapper, 1);
    const choices = wrapper.findAll('.tm-workspace-option');
    expect(choices[0]!.attributes('aria-disabled')).toBe('true');
    expect(choices[1]!.attributes('aria-checked')).toBe('true');
    const confirm = submitButton(wrapper, '确认更换母号');
    expect(confirm.attributes('disabled')).toBeUndefined();
    await confirm.trigger('click');
    await flushPromises();
    expect(api.updateTeam).toHaveBeenCalledWith('9007199254740997', {
      expected_revision: 4,
      manager_account_id: nextManagerId,
      probe_id: '31',
      probe_revision: 7,
    });
  });

  it('编辑使用 Team id 与 name，保留修订校验', async () => {
    const api = apiFor();
    const wrapper = mount(TeamEditModal, {
      attachTo: document.body,
      props: { api, team, open: true, visible: true },
    });
    mounted.push(wrapper);
    expect(wrapper.text()).toContain('远端团队');
    await wrapper.find('form').trigger('submit');
    await flushPromises();
    expect(api.updateTeam).toHaveBeenCalledWith('9007199254740997', {
      expected_revision: 4,
      display_name: '本地团队',
      planned_member_limit: 5,
    });
  });
});
