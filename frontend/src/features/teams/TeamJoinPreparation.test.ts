// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import TeamJoinModal from './TeamJoinModal.vue';
import { type TeamsApi } from '../../api/teams';
import type { TeamDTO } from './contracts';
import {
  registerTeamModalTestHooks,
  pendingResponse,
  joinTeam,
  joinPreview,
  createJoinApi,
} from '../../../tests/support/teams/teamModalTestFixtures';

registerTeamModalTestHooks();

describe('Team 加入预检与上限', () => {
  it('TeamJoinModal：七桶预检补上限，仅提交目标并首次读取分页回执', async () => {
    let limitSet = false;
    const api = createJoinApi({
      previewJoin: vi.fn(async () => joinPreview(limitSet)),
      updateTeam: vi.fn(async () => {
        limitSet = true;
        return { team: { ...joinTeam, revision: 5, purchased_seats: null, planned_member_limit: 12 } };
      }),
    });
    const wrapper = mount(TeamJoinModal, {
      attachTo: document.body,
      props: {
        open: true,
        api,
        initialTeam: { ...joinTeam, purchased_seats: null, planned_member_limit: null },
        target: {
          mode: 'explicit',
          accountIds: ['3001'],
          expectedEmails: { '3001': 'free-01@example.test' },
        },
        visible: true,
        formatDateTime: (value) => value || '—',
      },
    });
    await flushPromises();
    expect(wrapper.text()).toContain('需先设置本地计划人数上限');
    const confirm = () => wrapper.findAll('button').find((b) => b.text().includes('确认发起加入'))!;
    expect(confirm().attributes('disabled')).toBeDefined();
    await wrapper.find('input[aria-label="本地计划人数上限"]').setValue('12');
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('设置本地计划人数上限并重新核算'))!
      .trigger('click');
    await flushPromises();
    expect(confirm().attributes('disabled')).toBeUndefined();
    await confirm().trigger('click');
    await flushPromises();
    expect(api.submitJoin).toHaveBeenCalledWith(joinTeam.id, {
      account_ids: ['3001'],
      expected_emails: { '3001': 'free-01@example.test' },
    });
    expect(api.getJoinRequest).toHaveBeenCalledWith(
      joinTeam.id,
      '9501',
      { page: 1, page_size: 20 },
      expect.any(AbortSignal),
    );
    expect(wrapper.text()).toContain('#9501');
    expect(wrapper.text()).toContain('#3001');
    expect(wrapper.text()).toContain('待处理');
    expect(wrapper.text()).not.toContain('预检抽样');
    wrapper.unmount();
  });

  it('TeamJoinModal：同 Team 活跃目标仍可提交，selection_revision 为整数', async () => {
    const preview = joinPreview();
    preview.counts.new_count = 0;
    preview.counts.same_team_active_count = 1;
    const api = createJoinApi({ previewJoin: vi.fn(async () => preview) });
    const wrapper = mount(TeamJoinModal, {
      attachTo: document.body,
      props: {
        open: true,
        api,
        initialTeam: joinTeam,
        target: { mode: 'selection', selectionId: '71', selectionRevision: 3 },
        visible: true,
        formatDateTime: (value) => value || '—',
      },
    });
    await flushPromises();
    expect(api.previewJoin).toHaveBeenCalledWith(
      joinTeam.id,
      { selection_id: '71', selection_revision: 3 },
      expect.any(AbortSignal),
    );
    const confirm = wrapper.findAll('button').find((b) => b.text().includes('确认发起加入'))!;
    expect(confirm.attributes('disabled')).toBeUndefined();
    await confirm.trigger('click');
    await flushPromises();
    expect(api.submitJoin).toHaveBeenCalledWith(joinTeam.id, { selection_id: '71', selection_revision: 3 });
    wrapper.unmount();
  });

  it.each([
    [1, true],
    [0, false],
  ] as const)(
    'TeamJoinModal：满员时新增占席 %s 可继续受理，等待提示遵循净新增需求',
    async (additionalRequired, shouldShowWaiting) => {
      const preview = joinPreview();
      preview.capacity.occupied_count = 2;
      preview.capacity.effective_limit = 2;
      preview.capacity.additional_required = additionalRequired;
      preview.capacity.available_count = 0;
      preview.capacity.can_submit = true;
      if (additionalRequired === 0) {
        preview.counts.new_count = 0;
        preview.counts.same_team_active_count = 1;
      }
      const api = createJoinApi({ previewJoin: vi.fn(async () => preview) });
      const wrapper = mount(TeamJoinModal, {
        attachTo: document.body,
        props: {
          open: true,
          api,
          initialTeam: joinTeam,
          target: { mode: 'explicit', accountIds: ['3001'] },
          visible: true,
          formatDateTime: (value) => value || '—',
        },
      });
      try {
        await flushPromises();
        const confirm = wrapper.findAll('button').find((b) => b.text().includes('确认发起加入'))!;
        expect(confirm.attributes('disabled')).toBeUndefined();
        expect(wrapper.text().includes('请求受理后将等待可用席位，不会超额增购')).toBe(shouldShowWaiting);
        await confirm.trigger('click');
        await flushPromises();
        expect(api.submitJoin).toHaveBeenCalledWith(joinTeam.id, { account_ids: ['3001'] });
      } finally {
        wrapper.unmount();
      }
    },
  );

  it('TeamJoinModal：只读取工作区选项首页，并按本页唯一结果自动预检', async () => {
    const api = createJoinApi({
      list: vi.fn(async () => ({
        items: [joinTeam],
        total: 51,
        page: 1,
        page_size: 20,
        revision: 'teams:1',
      })),
    });
    const wrapper = mount(TeamJoinModal, {
      attachTo: document.body,
      props: {
        open: true,
        api,
        target: { mode: 'explicit', accountIds: ['3001'] },
        visible: true,
        formatDateTime: (value) => value || '—',
      },
    });
    try {
      await flushPromises();
      expect(api.list).toHaveBeenCalledExactlyOnceWith(
        { page: 1, page_size: 50, include_facets: '0' },
        expect.any(AbortSignal),
      );
      expect(api.previewJoin).toHaveBeenCalledExactlyOnceWith(
        joinTeam.id,
        { account_ids: ['3001'] },
        expect.any(AbortSignal),
      );
    } finally {
      wrapper.unmount();
    }
  });

  it('TeamJoinModal：保存上限期间禁切 Team，旧 Team 的迟到保存不能覆盖新目标', async () => {
    const pendingSave = pendingResponse<Awaited<ReturnType<TeamsApi['updateTeam']>>>();
    const otherTeam: TeamDTO = {
      ...joinTeam,
      id: '9007199254740994',
      workspace_id: 'ws-beta',
      name: 'Beta',
      display_name: 'Beta 研发组',
    };
    const api = createJoinApi({
      list: vi.fn(async () => ({
        items: [joinTeam, otherTeam],
        total: 2,
        page: 1,
        page_size: 50,
        revision: 'teams:2',
      })),
      previewJoin: vi.fn<TeamsApi['previewJoin']>(async (teamId) => ({
        ...joinPreview(teamId === otherTeam.id),
        team_id: teamId,
      })),
      updateTeam: vi.fn(() => pendingSave.promise),
    });
    const wrapper = mount(TeamJoinModal, {
      attachTo: document.body,
      props: {
        open: true,
        api,
        target: { mode: 'explicit', accountIds: ['3001'] },
        visible: true,
        formatDateTime: (value) => value || '—',
      },
    });
    try {
      await flushPromises();
      await wrapper.find('select[aria-label="选择目标 Team"]').setValue(joinTeam.id);
      await flushPromises();
      await wrapper.find('input[aria-label="本地计划人数上限"]').setValue('12');
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('设置本地计划人数上限并重新核算'))!
        .trigger('click');
      expect(wrapper.find('select[aria-label="选择目标 Team"]').attributes('disabled')).toBeDefined();
      await wrapper.setProps({
        initialTeam: otherTeam,
        target: { mode: 'explicit', accountIds: ['3002'], targetTeamId: otherTeam.id },
      });
      await flushPromises();
      pendingSave.resolve({ team: { ...joinTeam, revision: 5, planned_member_limit: 12 } });
      await flushPromises();
      expect(wrapper.text()).toContain('Beta 研发组');
      expect(wrapper.emitted('teamUpdated')).toBeUndefined();
      expect(api.previewJoin).toHaveBeenLastCalledWith(
        otherTeam.id,
        { account_ids: ['3002'] },
        expect.any(AbortSignal),
      );
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      expect(api.submitJoin).toHaveBeenCalledWith(otherTeam.id, { account_ids: ['3002'] });
    } finally {
      wrapper.unmount();
    }
  });

  it.each(['成功', '失败'] as const)(
    'TeamJoinModal：隐藏使旧上限保存失效，迟到%s不干扰恢复后的新保存',
    async (outcome) => {
      type SaveResponse = Awaited<ReturnType<TeamsApi['updateTeam']>>;
      const oldSave = pendingResponse<SaveResponse>();
      const newSave = pendingResponse<SaveResponse>();
      const api = createJoinApi({
        previewJoin: vi.fn(async () => joinPreview(false)),
        updateTeam: vi
          .fn<TeamsApi['updateTeam']>()
          .mockImplementationOnce(() => oldSave.promise)
          .mockImplementationOnce(() => newSave.promise),
      });
      const wrapper = mount(TeamJoinModal, {
        attachTo: document.body,
        props: {
          open: true,
          api,
          initialTeam: joinTeam,
          target: { mode: 'explicit', accountIds: ['3001'] },
          visible: true,
          formatDateTime: (value) => value || '—',
        },
      });
      try {
        await flushPromises();
        await wrapper.find('input[aria-label="本地计划人数上限"]').setValue('12');
        const saveButton = () =>
          wrapper
            .findAll('button')
            .find(
              (b) => b.text().includes('设置本地计划人数上限并重新核算') || b.text().includes('保存核算中'),
            )!;
        await saveButton().trigger('click');
        await wrapper.setProps({ visible: false });
        expect(wrapper.find('dialog').attributes('aria-busy')).toBe('false');
        await wrapper.setProps({ visible: true });
        await wrapper.find('input[aria-label="本地计划人数上限"]').setValue('13');
        await saveButton().trigger('click');
        if (outcome === '成功') oldSave.resolve({ team: { ...joinTeam, planned_member_limit: 12 } });
        else oldSave.reject(new Error('旧保存失败'));
        await flushPromises();
        expect(saveButton().text()).toContain('保存核算中');
        expect(saveButton().attributes('disabled')).toBeDefined();
        expect(wrapper.emitted('teamUpdated')).toBeUndefined();
        expect(wrapper.text()).not.toContain('旧保存失败');
        const updatedTeam = { ...joinTeam, revision: 5, planned_member_limit: 13 };
        newSave.resolve({ team: updatedTeam });
        await flushPromises();
        expect(wrapper.emitted('teamUpdated')?.[0]).toEqual([updatedTeam]);
        expect(saveButton().attributes('disabled')).toBeUndefined();
      } finally {
        wrapper.unmount();
      }
    },
  );

  it('TeamJoinModal：保存响应 Team 不匹配时保留当前目标并显示核对错误', async () => {
    const api = createJoinApi({
      previewJoin: vi.fn(async () => joinPreview(false)),
      updateTeam: vi.fn(async () => ({ team: { ...joinTeam, id: '9007199254740994' } })),
    });
    const wrapper = mount(TeamJoinModal, {
      attachTo: document.body,
      props: {
        open: true,
        api,
        initialTeam: joinTeam,
        target: { mode: 'explicit', accountIds: ['3001'] },
        visible: true,
        formatDateTime: (value) => value || '—',
      },
    });
    try {
      await flushPromises();
      await wrapper.find('input[aria-label="本地计划人数上限"]').setValue('12');
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('设置本地计划人数上限并重新核算'))!
        .trigger('click');
      await flushPromises();
      expect(wrapper.text()).toContain('保存响应的工作区与当前目标不一致');
      expect(wrapper.emitted('teamUpdated')).toBeUndefined();
      expect(api.previewJoin).toHaveBeenCalledTimes(1);
    } finally {
      wrapper.unmount();
    }
  });
});
