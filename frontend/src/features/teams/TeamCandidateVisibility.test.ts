// @vitest-environment jsdom
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils';
import { nextTick } from 'vue';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { TeamsApi } from '../../api/teams';
import TeamCandidatePickerModal from './TeamCandidatePickerModal.vue';
import TeamsPageShell from './TeamsPageShell.vue';
import type {
  CandidateResolveResponse,
  TeamCandidateDTO,
  TeamCandidatesListResponse,
  TeamDTO,
} from './contracts';

const team: TeamDTO = {
  id: '9007199254740993',
  revision: 4,
  workspace_id: 'visibility-test',
  name: '候选账号示例',
  display_name: null,
  manager_account: { id: '10', email: 'manager@example.test', archived: false },
  role: 'owner',
  purchased_seats: 10,
  planned_member_limit: 8,
  confirmed_member_count: 0,
  pending_invite_count: 0,
  processing_count: 0,
  last_sync_status: 'success',
  last_synced_at: null,
};
const anotherTeam = { ...team, id: '9007199254740997', workspace_id: 'other-team' };
const defaults = { page: 1, page_size: 20, scope: 'unassigned', archived: '0' };
const account = (id: string, email: string): TeamCandidateDTO => ({
  account: { id, email, archived: false },
  category: 'new',
  auth_capability: 'available',
  has_access_token: true,
  has_password: true,
  totp_enabled: true,
  email_status: 'unmarked',
  other_teams: [],
  disabled: false,
  reason_code: null,
});
const first = account('9007199254740995', 'first@example.test');
const second = account('9007199254740999', 'second@example.test');
const stale = account('9007199254741001', 'stale@example.test');
const refreshedFirst = account(first.account.id, 'updated@example.test');
const wrappers: VueWrapper[] = [];
const dialogPrototype = HTMLDialogElement.prototype;
const originalShowModal = Object.getOwnPropertyDescriptor(dialogPrototype, 'showModal');
const originalClose = Object.getOwnPropertyDescriptor(dialogPrototype, 'close');

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
function candidates(item: TeamCandidateDTO, page = 1): TeamCandidatesListResponse {
  return { items: [item], total: 60, page, page_size: 20, revision: 'candidates:test' };
}
function resolved(item: TeamCandidateDTO): CandidateResolveResponse {
  return {
    requested_count: 1,
    unique_count: 1,
    duplicate_count: 0,
    items: [{ input: item.account.id, match_status: 'matched', reason_code: null, candidates: [item] }],
  };
}

let hidden = false;
async function browserHidden(value: boolean) {
  hidden = value;
  document.dispatchEvent(new Event('visibilitychange'));
  await nextTick();
}

beforeEach(() => {
  hidden = false;
  vi.spyOn(document, 'hidden', 'get').mockImplementation(() => hidden);
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
  if (!originalShowModal)
    dialogPrototype.showModal = function () {
      this.setAttribute('open', '');
    };
  if (!originalClose)
    dialogPrototype.close = function () {
      this.removeAttribute('open');
    };
});
afterEach(() => {
  for (const wrapper of wrappers.splice(0)) wrapper.unmount();
  if (!originalShowModal) Reflect.deleteProperty(dialogPrototype, 'showModal');
  if (!originalClose) Reflect.deleteProperty(dialogPrototype, 'close');
  vi.restoreAllMocks();
  vi.useRealTimers();
});

async function mountPicker(visible = true) {
  const listCandidates = vi.fn<TeamsApi['listCandidates']>(async (_, query) =>
    candidates(query.page === 2 ? second : first, query.page),
  );
  const resolveCandidates = vi
    .fn<TeamsApi['resolveCandidates']>()
    .mockResolvedValue(resolved(refreshedFirst));
  const api = { listCandidates, resolveCandidates } as unknown as TeamsApi;
  const wrapper = mount(TeamCandidatePickerModal, {
    attachTo: document.body,
    props: { open: true, visible, team, api },
  });
  wrappers.push(wrapper);
  await flushPromises();
  const button = (name: string) => wrapper.findAll('button').find((item) => item.text() === name)!;
  const search = wrapper.get<HTMLInputElement>('input[aria-label="搜索候选账号"]');
  const checkbox = () => wrapper.get<HTMLInputElement>('.tm-candidate-row input');
  const dialog = () => wrapper.get<HTMLDialogElement>('dialog');
  const listQueries = () => listCandidates.mock.calls.map(([teamId, query]) => [teamId, query]);
  return { wrapper, listCandidates, resolveCandidates, button, search, checkbox, dialog, listQueries };
}

describe('Team 候选弹窗可见性', () => {
  it.each(['应用切页', '浏览器隐藏'] as const)(
    '%s取消在途读取，恢复时按最终查询读一次并保留选区',
    async (source) => {
      const picker = await mountPicker();
      const { wrapper, listCandidates, resolveCandidates, button, search, checkbox, dialog, listQueries } =
        picker;
      await checkbox().setValue(true);
      await button('下一页').trigger('click');
      await flushPromises();
      await checkbox().setValue(true);
      expect(wrapper.text()).toContain('已选 2 个候选账号');
      expect(listQueries()).toEqual([
        [team.id, defaults],
        [team.id, { ...defaults, page: 2 }],
      ]);

      const oldList = deferred<TeamCandidatesListResponse>();
      const oldPaste = deferred<CandidateResolveResponse>();
      listCandidates.mockReturnValueOnce(oldList.promise);
      resolveCandidates.mockReturnValueOnce(oldPaste.promise);
      await button('下一页').trigger('click');
      await button('批量粘贴邮箱或账号 ID').trigger('click');
      await wrapper.get('textarea').setValue(stale.account.id);
      await button('解析并勾选').trigger('click');
      expect(dialog().attributes('aria-busy')).toBe('true');
      expect(listQueries().at(-1)).toEqual([team.id, { ...defaults, page: 3 }]);
      expect(resolveCandidates).toHaveBeenCalledExactlyOnceWith(
        team.id,
        [stale.account.id],
        expect.any(AbortSignal),
      );

      const lastListSignal = listCandidates.mock.calls.at(-1)?.[2];
      const pasteSignal = resolveCandidates.mock.calls.at(-1)?.[2];
      const setHidden = (value: boolean) =>
        source === '应用切页' ? wrapper.setProps({ visible: !value }) : browserHidden(value);
      await setHidden(true);
      expect(lastListSignal?.aborted).toBe(true);
      expect(pasteSignal?.aborted).toBe(true);
      expect(dialog().element.open).toBe(false);
      expect(dialog().attributes('aria-busy')).toBe('false');

      vi.useFakeTimers();
      await search.setValue('隐藏期间首次搜索');
      await vi.advanceTimersByTimeAsync(260);
      await button('包含归档账号').trigger('click');
      await button('解析并勾选').trigger('click');
      await search.setValue(' 最终搜索 ');
      await vi.advanceTimersByTimeAsync(100);
      expect(listCandidates).toHaveBeenCalledTimes(3);
      expect(resolveCandidates).toHaveBeenCalledTimes(1);

      listCandidates.mockResolvedValueOnce(candidates(refreshedFirst));
      await setHidden(false);
      await vi.advanceTimersByTimeAsync(400);
      expect(listQueries()).toEqual([
        [team.id, defaults],
        [team.id, { ...defaults, page: 2 }],
        [team.id, { ...defaults, page: 3 }],
        [team.id, { ...defaults, q: '最终搜索', archived: 'all' }],
      ]);
      expect(dialog().element.open).toBe(true);
      expect(wrapper.get<HTMLTextAreaElement>('textarea').element.value).toBe(stale.account.id);
      expect(resolveCandidates).toHaveBeenCalledTimes(1);

      oldList.resolve(candidates(stale, 3));
      oldPaste.resolve(resolved(stale));
      await vi.advanceTimersByTimeAsync(0);
      expect(wrapper.text()).toContain(refreshedFirst.account.email);
      expect(wrapper.text()).not.toContain(stale.account.email);
      expect(wrapper.emitted('notify')).toBeUndefined();
      expect(checkbox().element.checked).toBe(true);
      expect(wrapper.text()).toContain('已选 2 个候选账号');
      expect(dialog().attributes('aria-busy')).toBe('false');
      await button('下一步：本地预览与席位核对').trigger('click');
      expect(wrapper.emitted('confirmCandidates')).toEqual([
        [
          {
            accountIds: [first.account.id, second.account.id],
            expectedEmails: {
              [first.account.id]: first.account.email,
              [second.account.id]: second.account.email,
            },
          },
        ],
      ]);
    },
  );

  it('挂载时两处都隐藏，只有两处都恢复后才读取一次', async () => {
    await browserHidden(true);
    const { wrapper, dialog, listQueries } = await mountPicker(false);
    expect(dialog().element.open).toBe(false);
    expect(listQueries()).toEqual([]);
    await wrapper.setProps({ visible: true });
    await flushPromises();
    expect(dialog().element.open).toBe(false);
    expect(listQueries()).toEqual([]);

    await browserHidden(false);
    await browserHidden(false);
    await flushPromises();
    expect(dialog().element.open).toBe(true);
    expect(listQueries()).toEqual([[team.id, defaults]]);
  });

  it.each(['真正关闭', '更换 Team'] as const)('%s后清除旧会话，仅用新会话默认条件读取', async (source) => {
    const { wrapper, button, search, checkbox, dialog, listQueries } = await mountPicker();
    vi.useFakeTimers();
    await checkbox().setValue(true);
    await button('包含归档账号').trigger('click');
    await button('有 Token').trigger('click');
    await button('批量粘贴邮箱或账号 ID').trigger('click');
    await wrapper.get('textarea').setValue('custom@example.test');
    await search.setValue('已提交');
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    await search.setValue('旧会话草稿');
    const readsBeforeReset = listQueries().length;

    if (source === '真正关闭') {
      await wrapper.get('button[aria-label="关闭候选选人器"]').trigger('click');
      expect(wrapper.emitted('close')).toEqual([[]]);
      await wrapper.setProps({ open: false });
      expect(dialog().element.open).toBe(false);
      await wrapper.setProps({ open: true });
    } else {
      await wrapper.setProps({ team: anotherTeam });
    }
    await vi.advanceTimersByTimeAsync(300);
    expect(listQueries().slice(readsBeforeReset)).toEqual([
      [source === '真正关闭' ? team.id : anotherTeam.id, defaults],
    ]);
    expect(search.element.value).toBe('');
    expect(wrapper.text()).toContain('已选 0 个候选账号');
    expect(wrapper.find('textarea').exists()).toBe(false);
    expect(checkbox().element.checked).toBe(false);
  });
});

it('通过 Team 挂载入口临时隐藏候选弹窗可恢复，主动关闭后重开重置', async () => {
  const list = vi.fn<TeamsApi['list']>().mockResolvedValue({
    items: [team],
    total: 1,
    page: 1,
    page_size: 20,
    revision: 'teams:test',
  });
  const listCandidates = vi.fn<TeamsApi['listCandidates']>().mockResolvedValue(candidates(first));
  const api = { list, listCandidates } as unknown as TeamsApi;
  const wrapper = mount(TeamsPageShell, {
    attachTo: document.body,
    props: {
      api,
      callbacks: {
        notify: vi.fn(),
        formatDateTime: (value) => value || '—',
        openTask: vi.fn(),
        openTasksForTeam: vi.fn(),
        openAccountDetail: vi.fn(),
        openAccountsCandidateMode: vi.fn(),
        onNavigation: vi.fn(),
      },
    },
  });
  const app = wrapper.vm as unknown as {
    setVisible(v: boolean): void;
    closeDialogs(o?: { preserveCandidate?: boolean }): void;
  };
  try {
    await flushPromises();
    const page = wrapper;
    const reopen = () => page.get('button[title="选择账号批量邀请并自动加入"]').trigger('click');
    const picker = page.get<HTMLDialogElement>('dialog[aria-labelledby="teamCandidatePickerTitle"]');
    const search = page.get<HTMLInputElement>('input[aria-label="搜索候选账号"]');
    const checkbox = () => picker.get<HTMLInputElement>('.tm-candidate-row input');
    await reopen();
    await flushPromises();
    await search.setValue('已选账号');
    await search.trigger('keydown', { key: 'Enter' });
    await flushPromises();
    await checkbox().setValue(true);
    expect(picker.element.open).toBe(true);
    expect(listCandidates).toHaveBeenCalledTimes(2);

    app.setVisible(false);
    app.closeDialogs({ preserveCandidate: true });
    await browserHidden(true);
    expect(picker.element.open).toBe(false);
    expect(listCandidates).toHaveBeenCalledTimes(2);

    app.setVisible(true);
    await browserHidden(false);
    await flushPromises();
    expect(picker.element.open).toBe(true);
    expect(checkbox().element.checked).toBe(true);
    expect(listCandidates.mock.calls.map(([id, query]) => [id, query])).toEqual([
      [team.id, defaults],
      [team.id, { ...defaults, q: '已选账号' }],
      [team.id, { ...defaults, q: '已选账号' }],
    ]);

    app.closeDialogs();
    await nextTick();
    expect(picker.element.open).toBe(false);
    await reopen();
    await flushPromises();
    expect(picker.element.open).toBe(true);
    expect(checkbox().element.checked).toBe(false);
    expect(search.element.value).toBe('');
    expect(listCandidates).toHaveBeenCalledTimes(4);
    expect(listCandidates).toHaveBeenLastCalledWith(team.id, defaults, expect.any(AbortSignal));
  } finally {
    wrapper.unmount();
  }
});
