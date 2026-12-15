// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import TeamBindModal from './TeamBindModal.vue';
import TeamCandidatePickerModal from './TeamCandidatePickerModal.vue';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import type { CandidateResolveResponse } from './contracts';
import {
  registerTeamModalTestHooks,
  pendingResponse,
  resolvedCandidate,
  createStubTeamsApi,
  joinTeam,
  createJoinApi,
} from '../../../tests/support/teams/teamModalTestFixtures';

registerTeamModalTestHooks();

describe('Team 模态框交互契约测试', () => {
  it('TeamBindModal：保留 64 位母号 ID、自动单选 suggested_workspace_id 并处理已绑定工作区跳转', async () => {
    const api = createStubTeamsApi({
      createTeam: vi.fn(async () => {
        throw new TeamApiError('该工作区已在本地绑定', 409, {
          code: 'team_already_bound',
          details: { existing_team_id: '9007199254740993' },
        });
      }),
    });
    const wrapper = mount(TeamBindModal, {
      attachTo: document.body,
      props: { open: true, api, mode: 'bind', visible: true },
    });
    await flushPromises();
    expect(wrapper.text()).toContain('manager@example.test');
    expect(wrapper.text()).toContain('#9007199254740999');

    const probeBtn = wrapper.findAll('button').find((b) => b.text().includes('探测并核验工作区'));
    expect(probeBtn).toBeTruthy();
    await probeBtn!.trigger('click');
    await flushPromises();
    expect(api.createBindingProbe).toHaveBeenCalledWith(
      { manager_account_id: '9007199254740999' },
      expect.any(AbortSignal),
    );

    vi.advanceTimersByTime(1600);
    await flushPromises();
    expect(wrapper.text()).toContain('New Team Workspace');
    expect(wrapper.text()).toContain('未返回席位');

    const submitBtn = wrapper.findAll('button').find((b) => b.text().includes('确认绑定工作区'));
    expect(submitBtn!.attributes('disabled')).toBeUndefined();
    await submitBtn!.trigger('click');
    await flushPromises();

    expect(wrapper.text()).toContain('打开已绑定 Team');
    const jumpBtn = wrapper.findAll('button').find((b) => b.text().includes('打开已绑定 Team'));
    await jumpBtn!.trigger('click');
    expect(wrapper.emitted('openExistingTeam')?.[0]).toEqual(['9007199254740993']);
    wrapper.unmount();
  });

  it('TeamCandidatePickerModal：真实候选与解析 DTO 勾选并冻结邮箱快照', async () => {
    const api = createJoinApi();
    const wrapper = mount(TeamCandidatePickerModal, {
      attachTo: document.body,
      props: { open: true, api, team: joinTeam, visible: true },
    });
    await flushPromises();
    const rows = wrapper.findAll('.tm-candidate-row');
    expect(rows).toHaveLength(2);
    expect(rows[1]!.classes()).toContain('is-disabled');
    expect(rows[1]!.text()).toContain('Other Team');
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('批量粘贴邮箱或账号 ID'))!
      .trigger('click');
    await wrapper.find('textarea').setValue('free-01@example.test\nghost@example.test');
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('解析并勾选'))!
      .trigger('click');
    await flushPromises();
    expect(wrapper.emitted('notify')).toEqual([['已解析并勾选 1 个可选账号']]);
    expect(wrapper.text()).not.toContain('自动勾选可选');
    expect(wrapper.text()).toContain('未找到项：ghost@example.test');
    expect(wrapper.text()).toContain('已选 1 个候选账号');
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('下一步：本地预览与席位核对'))!
      .trigger('click');
    expect(wrapper.emitted('confirmCandidates')?.[0]).toEqual([
      {
        accountIds: ['3001'],
        expectedEmails: { '3001': 'free-01@example.test' },
      },
    ]);
    wrapper.unmount();
  });

  it('TeamCandidatePickerModal：重复解析已选账号不改写首次邮箱快照', async () => {
    const api = createJoinApi();
    const wrapper = mount(TeamCandidatePickerModal, {
      attachTo: document.body,
      props: { open: true, api, team: joinTeam, visible: true },
    });
    await flushPromises();
    await wrapper.findAll('.tm-candidate-row')[0]!.find('input').setValue(true);
    vi.mocked(api.resolveCandidates).mockResolvedValueOnce({
      requested_count: 1,
      unique_count: 1,
      duplicate_count: 0,
      items: [
        {
          input: '3001',
          match_status: 'matched',
          reason_code: null,
          candidates: [
            {
              account: { id: '3001', email: 'changed@example.test', archived: false },
              category: 'new',
              auth_capability: 'available',
              has_access_token: true,
              has_password: true,
              totp_enabled: true,
              email_status: 'unmarked',
              other_teams: [],
              disabled: false,
              reason_code: null,
            },
          ],
        },
      ],
    });
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('批量粘贴邮箱或账号 ID'))!
      .trigger('click');
    await wrapper.find('textarea').setValue('3001');
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('解析并勾选'))!
      .trigger('click');
    await flushPromises();
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('下一步：本地预览与席位核对'))!
      .trigger('click');
    expect(wrapper.emitted('confirmCandidates')?.[0]).toEqual([
      {
        accountIds: ['3001'],
        expectedEmails: { '3001': 'free-01@example.test' },
      },
    ]);
    wrapper.unmount();
  });

  it.each(['关闭', '隐藏'] as const)(
    'TeamCandidatePickerModal：解析期间%s再恢复可重新解析，旧响应不能结束新解析',
    async (transition) => {
      const oldResolve = pendingResponse<CandidateResolveResponse>();
      const newResolve = pendingResponse<CandidateResolveResponse>();
      const api = createJoinApi({
        resolveCandidates: vi
          .fn<TeamsApi['resolveCandidates']>()
          .mockImplementationOnce(() => oldResolve.promise)
          .mockImplementationOnce(() => newResolve.promise),
      });
      const wrapper = mount(TeamCandidatePickerModal, {
        attachTo: document.body,
        props: { open: true, api, team: joinTeam, visible: true },
      });
      try {
        await flushPromises();
        const startResolve = async (input: string) => {
          if (!wrapper.find('textarea').exists()) {
            await wrapper
              .findAll('button')
              .find((b) => b.text().includes('批量粘贴邮箱或账号 ID'))!
              .trigger('click');
          }
          await wrapper.find('textarea').setValue(input);
          await wrapper
            .findAll('button')
            .find((b) => b.text().includes('解析并勾选'))!
            .trigger('click');
        };
        await startResolve('3001');
        expect(wrapper.find('textarea').attributes('disabled')).toBeDefined();
        if (transition === '关闭') {
          await wrapper.find('button[aria-label="关闭候选选人器"]').trigger('click');
          await wrapper.setProps({ open: false });
        } else {
          await wrapper.setProps({ visible: false });
        }
        expect(wrapper.find('dialog').attributes('aria-busy')).toBe('false');
        await wrapper.setProps(transition === '关闭' ? { open: true } : { visible: true });
        await flushPromises();
        await startResolve('3003');
        expect(wrapper.find('textarea').attributes('disabled')).toBeDefined();
        oldResolve.resolve(resolvedCandidate('3001', 'old@example.test'));
        await flushPromises();
        expect(wrapper.find('textarea').attributes('disabled')).toBeDefined();
        expect(wrapper.text()).toContain('已选 0 个候选账号');
        newResolve.resolve(resolvedCandidate('3003', 'new@example.test'));
        await flushPromises();
        expect(wrapper.find('textarea').attributes('disabled')).toBeUndefined();
        await wrapper
          .findAll('button')
          .find((b) => b.text().includes('下一步：本地预览与席位核对'))!
          .trigger('click');
        expect(wrapper.emitted('confirmCandidates')?.[0]).toEqual([
          {
            accountIds: ['3003'],
            expectedEmails: { '3003': 'new@example.test' },
          },
        ]);
      } finally {
        wrapper.unmount();
      }
    },
  );
});
