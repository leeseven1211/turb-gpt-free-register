// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { TeamApiError, type TeamsApi } from '../../api/teams';
import type { JoinRequestDTO, TeamDTO } from './contracts';
import TeamExternalInviteModal from './TeamExternalInviteModal.vue';

const team: TeamDTO = {
  id: '9007199254740993',
  revision: 8,
  workspace_id: 'workspace-alpha',
  name: 'Alpha',
  display_name: '朋友空间',
  manager_account: { id: '1001', email: 'owner@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 8,
  confirmed_member_count: 3,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: '2026-11-28T00:00:00Z',
};
const receipt: JoinRequestDTO = {
  id: '9101',
  team_id: team.id,
  operation: 'join',
  accepted: true,
  reused: false,
  status: 'preparing',
  waiting_reason_code: null,
  selection_id: null,
  selection_revision: null,
  batch_id: '9201',
  task_id: '9301',
  run_id: '9401',
  created_at: '2026-11-28T00:00:00Z',
  counts: {
    requested_count: 1,
    unique_count: 1,
    duplicate_count: 0,
    pending_count: 1,
    accepted_count: 0,
    reused_count: 0,
    skipped_count: 0,
    failed_count: 0,
  },
  capacity: {
    basis: 'purchased_seats',
    purchased_seats: 10,
    planned_member_limit: 8,
    effective_limit: 8,
    occupied_count: 3,
    available_count: 5,
    additional_required: 1,
    can_submit: true,
    blocking_reason_code: null,
  },
  items_url: `/api/teams/${team.id}/join-requests/9101`,
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (error: unknown) => void;
  const promise = new Promise<T>((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, resolve, reject };
}
const mounted: VueWrapper[] = [];
function openModal(inviteExternal = vi.fn<TeamsApi['inviteExternal']>(async () => receipt)) {
  const api = { inviteExternal } as unknown as TeamsApi;
  const wrapper = mount(TeamExternalInviteModal, {
    attachTo: document.body,
    props: { api, team, open: true, visible: true },
  });
  mounted.push(wrapper);
  return { api, wrapper };
}
beforeEach(() => {
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute('open', '');
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute('open');
  };
});
afterEach(() => {
  mounted.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.restoreAllMocks();
});

describe('外部账号邀请弹窗', () => {
  it('校验邮箱并展示非本系统管理说明，仅将受理结果交回列表追踪', async () => {
    const { api, wrapper } = openModal();
    await flushPromises();
    expect(wrapper.text()).toContain('非本系统管理');
    expect(wrapper.text()).toContain('由对方自行接受');
    await wrapper.find('input[type="email"]').setValue('not-an-email');
    await wrapper.find('form').trigger('submit');
    expect(api.inviteExternal).not.toHaveBeenCalled();
    expect(wrapper.find('[role="alert"]').text()).toContain('有效的邮箱');
    await wrapper.find('input[type="email"]').setValue('  friend@example.test  ');
    await wrapper.find('form').trigger('submit');
    await flushPromises();
    expect(api.inviteExternal).toHaveBeenCalledWith(
      team.id,
      { email: 'friend@example.test' },
      expect.any(AbortSignal),
    );
    expect(wrapper.emitted('submitted')).toEqual([[receipt, team.id]]);
    expect(wrapper.emitted('notify')).toEqual([['外部邀请请求已受理，可在邀请列表查看发送进度']]);
    expect(wrapper.emitted('close')).toHaveLength(1);
    expect(wrapper.emitted('notify')?.flat().join('')).not.toContain('邀请已发送');
  });

  it.each([
    {
      name: '新增成员超出上限',
      capacity: { occupied_count: 4, effective_limit: 4, additional_required: 1 },
      notice: '外部邀请请求已受理，当前占用 4 人，上限 4 人，名额不足，等待可用名额',
    },
    {
      name: '占用人数待同步',
      capacity: { occupied_count: null, effective_limit: 4, additional_required: 1 },
      notice: '外部邀请请求已受理，等待同步核对工作区人数与可用名额',
    },
    {
      name: '新增占席需求待同步',
      capacity: { occupied_count: 4, effective_limit: 4, additional_required: null },
      notice: '外部邀请请求已受理，等待同步核对工作区人数与可用名额',
    },
    {
      name: '人数上限待同步',
      capacity: { occupied_count: 4, effective_limit: null, additional_required: 1 },
      notice: '外部邀请请求已受理，等待同步核对工作区人数与可用名额',
    },
    {
      name: '满员但无需新增占席',
      capacity: { occupied_count: 4, effective_limit: 4, additional_required: 0 },
      notice: '外部邀请请求已受理，可在邀请列表查看发送进度',
    },
    {
      name: '新增后恰好达到上限',
      capacity: { occupied_count: 3, effective_limit: 4, additional_required: 1 },
      notice: '外部邀请请求已受理，可在邀请列表查看发送进度',
    },
  ])('$name - 说明受理后的容量状态并继续列表跟踪', async ({ capacity, notice }) => {
    const response: JoinRequestDTO = {
      ...receipt,
      capacity: { ...receipt.capacity, ...capacity },
    };
    const { wrapper } = openModal(vi.fn(async () => response));
    await wrapper.find('input').setValue('friend@example.test');
    await wrapper.find('form').trigger('submit');
    await flushPromises();
    expect(wrapper.emitted('notify')).toEqual([[notice]]);
    expect(wrapper.emitted('submitted')).toEqual([[response, team.id]]);
    expect(wrapper.emitted('close')).toHaveLength(1);
    expect(wrapper.find('button[type="submit"]').attributes('disabled')).toBeUndefined();
  });

  it('发送中防止重复提交，字段错误显示在邮箱附近并可重试', async () => {
    const pending = deferred<JoinRequestDTO>();
    const invite = vi.fn<TeamsApi['inviteExternal']>(() => pending.promise);
    const { wrapper } = openModal(invite);
    await wrapper.find('input').setValue('friend@example.test');
    await wrapper.find('form').trigger('submit');
    expect(wrapper.find('button[type="submit"]').attributes('disabled')).toBeDefined();
    await wrapper.find('form').trigger('submit');
    expect(invite).toHaveBeenCalledTimes(1);
    pending.reject(
      new TeamApiError('这个邮箱已经是工作区成员', 409, { code: 'already_team_member', field: 'email' }),
    );
    await flushPromises();
    expect(wrapper.find('[role="alert"]').text()).toContain('这个邮箱已经是工作区成员');
    expect(wrapper.find('input').attributes('aria-invalid')).toBe('true');
    expect(wrapper.find('button[type="submit"]').attributes('disabled')).toBeUndefined();
    expect(wrapper.emitted('submitted')).toBeUndefined();
  });

  it.each(['team', 'close', 'hidden'] as const)('切换 %s 后忽略旧响应并取消请求', async (change) => {
    const pending = deferred<JoinRequestDTO>();
    const invite = vi.fn<TeamsApi['inviteExternal']>(() => pending.promise);
    const { wrapper } = openModal(invite);
    await wrapper.find('input').setValue('friend@example.test');
    await wrapper.find('form').trigger('submit');
    const signal = invite.mock.calls[0]![2]!;
    if (change === 'team')
      await wrapper.setProps({ team: { ...team, id: '9007199254740994', name: 'Beta' } });
    if (change === 'close') await wrapper.setProps({ open: false });
    if (change === 'hidden') await wrapper.setProps({ visible: false });
    expect(signal.aborted).toBe(true);
    pending.resolve(receipt);
    await flushPromises();
    expect(wrapper.emitted('submitted')).toBeUndefined();
    expect(wrapper.emitted('notify')).toBeUndefined();
    expect(wrapper.emitted('close')).toBeUndefined();
    if (change === 'team') expect((wrapper.find('input').element as HTMLInputElement).value).toBe('');
  });
});
