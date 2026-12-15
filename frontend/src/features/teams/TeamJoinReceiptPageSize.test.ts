// @vitest-environment jsdom
import { flushPromises, mount } from '@vue/test-utils';
import { expect, it, vi } from 'vitest';
import { createTeamsApi, type TeamsApi } from '../../api/teams';
import type { JoinRequestDTO, JoinRequestItemsResponse } from './contracts';
import TeamJoinModal from './TeamJoinModal.vue';
import {
  createJoinApi,
  joinReceipt,
  joinTeam,
  registerTeamModalTestHooks,
} from '../../../tests/support/teams/teamModalTestFixtures';

registerTeamModalTestHooks();

const receiptId = '9007199254740995';
const taskId = '9007199254740997';
const runId = '9007199254740999';
const request: JoinRequestDTO = {
  ...joinReceipt(),
  id: receiptId,
  counts: { ...joinReceipt().counts, requested_count: 13, unique_count: 13, pending_count: 13 },
};

function responsePage(page: number, pageSize: number): Response {
  const data: JoinRequestItemsResponse = {
    request,
    total: 13,
    page,
    page_size: pageSize,
    revision: `receipt:${page}`,
    items: [
      {
        ordinal: page - 1,
        account_id: '3001',
        invitation_id: null,
        acceptance_status: 'accepted',
        task_id: taskId,
        run_id: runId,
        execution_status: 'queued',
        reason_code: null,
        message: null,
      },
    ],
  };
  const envelope = JSON.stringify({ ok: true, data })
    .replaceAll(`"${taskId}"`, taskId)
    .replaceAll(`"${runId}"`, runId);
  return new Response(envelope);
}

async function openReceipt(getJoinRequest: TeamsApi['getJoinRequest']) {
  const submitJoin = vi.fn<TeamsApi['submitJoin']>().mockResolvedValue(request);
  const api = createJoinApi({ getJoinRequest, submitJoin });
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
    .find((button) => button.text().includes('确认发起加入'))!
    .trigger('click');
  await flushPromises();
  return { wrapper, submitJoin };
}

it('回执翻页与轮询沿用响应页尺寸，保留原 GET 路径与精确 Task/Run', async () => {
  const fetchMock = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(responsePage(1, 6))
    .mockResolvedValueOnce(responsePage(2, 5))
    .mockResolvedValueOnce(responsePage(2, 5));
  vi.stubGlobal('fetch', fetchMock);
  const { wrapper, submitJoin } = await openReceipt(createTeamsApi().getJoinRequest);
  try {
    expect(wrapper.text()).toContain('第 1 / 3 页（共 13 条）');
    await wrapper
      .findAll('button')
      .find((button) => button.text() === '下一页')!
      .trigger('click');
    await flushPromises();
    expect(wrapper.text()).toContain('第 2 / 3 页（共 13 条）');
    await wrapper
      .findAll('button')
      .find((button) => button.text() === '查看任务')!
      .trigger('click');
    expect(wrapper.emitted('openTask')).toEqual([[taskId, runId]]);
    await vi.advanceTimersByTimeAsync(2999);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await vi.advanceTimersByTimeAsync(1);
    await flushPromises();

    const base = `/api/teams/${joinTeam.id}/join-requests/${receiptId}`;
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      `${base}?page=1&page_size=20`,
      `${base}?page=2&page_size=6`,
      `${base}?page=2&page_size=5`,
    ]);
    for (const [, init] of fetchMock.mock.calls) {
      expect(init?.method ?? 'GET').toBe('GET');
      expect(init?.credentials).toBe('same-origin');
      expect(init?.signal).toBeInstanceOf(AbortSignal);
    }
    expect(submitJoin).toHaveBeenCalledOnce();
  } finally {
    wrapper.unmount();
  }
});

it('隐藏取消在途明细，恢复优先原回执和上次尺寸，当前失败允许手动重试', async () => {
  let finishOld!: (response: Response) => void;
  const oldResponse = new Promise<Response>((resolve) => {
    finishOld = resolve;
  });
  const fetchMock = vi
    .fn<typeof fetch>()
    .mockResolvedValueOnce(responsePage(1, 6))
    .mockReturnValueOnce(oldResponse)
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          ok: false,
          error: { code: 'temporary', message: '读取回执失败', retryable: true },
        }),
        { status: 503 },
      ),
    )
    .mockResolvedValueOnce(responsePage(1, 6));
  vi.stubGlobal('fetch', fetchMock);
  const { wrapper, submitJoin } = await openReceipt(createTeamsApi().getJoinRequest);
  try {
    await wrapper
      .findAll('button')
      .find((button) => button.text() === '下一页')!
      .trigger('click');
    const oldSignal = fetchMock.mock.lastCall?.[1]?.signal;
    await wrapper.setProps({ visible: false });
    expect(oldSignal?.aborted).toBe(true);
    await vi.advanceTimersByTimeAsync(6000);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    await wrapper.setProps({ visible: true });
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain('读取回执失败');
    finishOld(responsePage(2, 2));
    await flushPromises();
    expect(wrapper.text()).toContain('第 1 / 3 页（共 13 条）');
    await wrapper
      .findAll('button')
      .find((button) => button.text() === '刷新回执')!
      .trigger('click');
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(fetchMock.mock.calls.map(([url]) => String(url).split('?')[1])).toEqual([
      'page=1&page_size=20',
      'page=2&page_size=6',
      'page=1&page_size=6',
      'page=1&page_size=6',
    ]);
    expect(submitJoin).toHaveBeenCalledOnce();
  } finally {
    wrapper.unmount();
  }
});
