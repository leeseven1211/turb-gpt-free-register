// @vitest-environment jsdom
import { describe, expect, it, vi } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import TeamJoinModal from './TeamJoinModal.vue';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import type { JoinRequestDTO, TeamDTO } from './contracts';
import {
  registerTeamModalTestHooks,
  pendingResponse,
  joinTeam,
  joinReceipt,
  createJoinApi,
} from '../../../tests/support/teams/teamModalTestFixtures';

registerTeamModalTestHooks();

describe('Team 加入回执', () => {
  it('TeamJoinModal：旧目标加入请求受理后上报捕获的 Team，不能覆盖新目标或清除其提交状态', async () => {
    const oldSubmit = pendingResponse<JoinRequestDTO>();
    const newSubmit = pendingResponse<JoinRequestDTO>();
    const otherTeam: TeamDTO = {
      ...joinTeam,
      id: '9007199254740994',
      workspace_id: 'ws-beta',
      name: 'Beta',
      display_name: 'Beta 研发组',
    };
    const api = createJoinApi({
      submitJoin: vi
        .fn<TeamsApi['submitJoin']>()
        .mockImplementationOnce(() => oldSubmit.promise)
        .mockImplementationOnce(() => newSubmit.promise),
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
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      await wrapper.setProps({ initialTeam: otherTeam, target: { mode: 'explicit', accountIds: ['3002'] } });
      await flushPromises();
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      oldSubmit.resolve(joinReceipt());
      await flushPromises();
      expect(wrapper.emitted('submitted')?.[0]).toEqual([joinReceipt(), joinTeam.id]);
      expect(wrapper.text()).not.toContain('#9501');
      expect(wrapper.text()).toContain('正在受理');
      expect(api.getJoinRequest).not.toHaveBeenCalled();
    } finally {
      wrapper.unmount();
    }
  });

  it('TeamJoinModal：旧目标加入冲突不重载当前 Team 或清除新提交状态', async () => {
    const oldSubmit = pendingResponse<JoinRequestDTO>();
    const newSubmit = pendingResponse<JoinRequestDTO>();
    const api = createJoinApi({
      submitJoin: vi
        .fn<TeamsApi['submitJoin']>()
        .mockImplementationOnce(() => oldSubmit.promise)
        .mockImplementationOnce(() => newSubmit.promise),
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
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      await wrapper.setProps({ target: { mode: 'explicit', accountIds: ['3002'] } });
      await flushPromises();
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      oldSubmit.reject(new TeamApiError('旧请求版本冲突', 409, { code: 'team_revision_conflict' }));
      await flushPromises();
      expect(wrapper.text()).toContain('正在受理');
      expect(wrapper.text()).not.toContain('旧请求版本冲突');
      expect(wrapper.text()).not.toContain('请二次确认后提交');
      expect(api.detail).not.toHaveBeenCalled();
      expect(api.previewJoin).toHaveBeenCalledTimes(2);
    } finally {
      wrapper.unmount();
    }
  });

  it('TeamJoinModal：同会话隐藏期间受理仍保留回执，恢复可读取且不会主动复活弹窗', async () => {
    const pendingSubmit = pendingResponse<JoinRequestDTO>();
    const api = createJoinApi({ submitJoin: vi.fn(() => pendingSubmit.promise) });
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
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      await wrapper.setProps({ visible: false });
      pendingSubmit.resolve(joinReceipt());
      await flushPromises();
      expect(wrapper.find('dialog').attributes('open')).toBeUndefined();
      expect(wrapper.emitted('submitted')?.[0]).toEqual([joinReceipt(), joinTeam.id]);
      expect(api.getJoinRequest).not.toHaveBeenCalled();
      await wrapper.setProps({ visible: true });
      await flushPromises();
      expect(wrapper.text()).toContain('#9501');
      expect(api.getJoinRequest).toHaveBeenCalledWith(
        joinTeam.id,
        '9501',
        { page: 1, page_size: 20 },
        expect.any(AbortSignal),
      );
    } finally {
      wrapper.unmount();
    }
  });

  it.each([
    ['preparing', '正在准备'],
    ['running', '执行中'],
    ['success', '已完成'],
    ['partial_success', '部分成功'],
    ['failed', '执行失败'],
  ] as const)('TeamJoinModal：回执展示真实 %s 状态和跨页失败总数', async (status, expectedStatus) => {
    const request: JoinRequestDTO = {
      ...joinReceipt(),
      status,
      counts: {
        ...joinReceipt().counts,
        requested_count: 21,
        unique_count: 21,
        accepted_count: 20,
        pending_count: 0,
        failed_count: 1,
      },
    };
    const api = createJoinApi({
      submitJoin: vi.fn(async () => request),
      getJoinRequest: vi.fn(async () => ({
        request,
        items: [],
        total: 21,
        page: 1,
        page_size: 20,
        revision: 'request:21',
      })),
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
      await wrapper
        .findAll('button')
        .find((b) => b.text().includes('确认发起加入'))!
        .trigger('click');
      await flushPromises();
      expect(wrapper.emitted('notify')).toEqual([[expect.stringContaining('请求已持久受理')]]);
      expect(wrapper.text()).not.toContain('请求已持久受理');
      expect(wrapper.text()).toContain('#9501');
      expect(wrapper.text()).toContain(expectedStatus);
      const failedStat = wrapper
        .findAll('.tm-preview-stat')
        .find((item) => item.find('span').text() === '受理失败');
      expect(failedStat?.find('strong').text()).toBe('1');
      expect(wrapper.text()).not.toContain('已受理并进入后台执行');
    } finally {
      wrapper.unmount();
    }
  });

  it('TeamJoinModal：按分页读取回执，运行中刷新并在隐藏后停止读取', async () => {
    const request = joinReceipt();
    request.counts.requested_count = 21;
    request.counts.unique_count = 21;
    request.counts.pending_count = 21;
    const api = createJoinApi({
      submitJoin: vi.fn(async () => request),
      getJoinRequest: vi.fn<TeamsApi['getJoinRequest']>(async (_team, _request, query) => ({
        request,
        total: 21,
        page: query?.page ?? 1,
        page_size: 20,
        revision: 'request:21',
        items: [
          {
            ordinal: query?.page === 2 ? 20 : 0,
            account_id: query?.page === 2 ? '3021' : '3001',
            invitation_id: null,
            acceptance_status: 'pending' as const,
            task_id: null,
            run_id: null,
            execution_status: 'none' as const,
            reason_code: null,
            message: null,
          },
        ],
      })),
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
    await flushPromises();
    await wrapper
      .findAll('button')
      .find((b) => b.text().includes('确认发起加入'))!
      .trigger('click');
    await flushPromises();
    await wrapper
      .findAll('button')
      .find((b) => b.text() === '下一页')!
      .trigger('click');
    await flushPromises();
    expect(wrapper.text()).toContain('#3021');
    expect(api.getJoinRequest).toHaveBeenLastCalledWith(
      joinTeam.id,
      '9501',
      { page: 2, page_size: 20 },
      expect.any(AbortSignal),
    );
    const count = vi.mocked(api.getJoinRequest).mock.calls.length;
    await vi.advanceTimersByTimeAsync(3000);
    await flushPromises();
    expect(api.getJoinRequest).toHaveBeenCalledTimes(count + 1);
    expect(api.getJoinRequest).toHaveBeenLastCalledWith(
      joinTeam.id,
      '9501',
      { page: 2, page_size: 20 },
      expect.any(AbortSignal),
    );
    await wrapper.setProps({ visible: false });
    await vi.advanceTimersByTimeAsync(6000);
    await flushPromises();
    expect(api.getJoinRequest).toHaveBeenCalledTimes(count + 1);
    await wrapper.setProps({ visible: true });
    await flushPromises();
    expect(wrapper.text()).toContain('#9501');
    expect(api.getJoinRequest).toHaveBeenCalledTimes(count + 2);
    wrapper.unmount();
  });
});
