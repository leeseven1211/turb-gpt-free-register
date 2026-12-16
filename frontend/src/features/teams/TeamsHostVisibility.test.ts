// @vitest-environment jsdom
import { flushPromises } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import { createAppCoordinator } from '../../app/appCoordinator';
import { createCapabilitiesStore } from '../../app/capabilitiesStore';
import type { TeamsDomainHandle } from '../../app/domainContracts';
import { createConsoleNavigation } from '../../app/navigation';
import type { AccountsJoinRequestPayload } from './contracts';

function createCoordinatorHarness() {
  let hidden = false;
  vi.spyOn(document, 'hidden', 'get').mockImplementation(() => hidden);

  const store = createCapabilitiesStore();
  const toast = vi.fn();
  const nav = createConsoleNavigation({
    hooks: {
      closeDialogs: () => coordinator.closeDialogs(),
      onActivate: () => coordinator.syncActivation(),
    },
  });
  const coordinator = createAppCoordinator({ nav, store, notify: toast });
  const handle: TeamsDomainHandle = {
    setVisible: vi.fn(),
    navigate: vi.fn(),
    navigationState: () => ({ tab: 'teams', view: 'list' }),
    openJoinFromAccounts: vi.fn(),
    closeDialogs: vi.fn(),
    refresh: vi.fn().mockResolvedValue(undefined),
  };
  coordinator.registerHandle('teams', handle);
  nav.activateTab('teams');
  coordinator.syncActivation();
  vi.mocked(handle.setVisible).mockClear();
  vi.mocked(handle.closeDialogs).mockClear();

  function setDocumentHidden(value: boolean): void {
    hidden = value;
    coordinator.onVisibilityChange();
  }

  return { nav, coordinator, handle, setDocumentHidden, toast };
}

const join: AccountsJoinRequestPayload = {
  mode: 'explicit',
  accountIds: ['9007199254740993'],
  expectedEmails: {},
  targetTeamId: '7',
};

afterEach(() => {
  vi.restoreAllMocks();
});

it('浏览器标签隐藏和恢复同步给 Vue，切离 Team 后不会误恢复可见', async () => {
  const { nav, coordinator, handle, setDocumentHidden } = createCoordinatorHarness();

  setDocumentHidden(true);
  expect(vi.mocked(handle.setVisible).mock.calls).toEqual([[false]]);
  expect(handle.closeDialogs).toHaveBeenCalledExactlyOnceWith({ preserveCandidate: true });
  setDocumentHidden(false);
  expect(vi.mocked(handle.setVisible).mock.calls).toEqual([[false], [true]]);

  nav.activateTab('overview');
  coordinator.syncActivation();
  expect(handle.closeDialogs).toHaveBeenLastCalledWith();
  setDocumentHidden(true);
  setDocumentHidden(false);
  expect(vi.mocked(handle.setVisible).mock.lastCall).toEqual([false]);
  nav.destroy();
});

it('可见性切换阻止派发时保留待交付入组操作，重复恢复只打开一次', async () => {
  const { nav, coordinator, handle, setDocumentHidden, toast } = createCoordinatorHarness();

  setDocumentHidden(true);
  await coordinator.openJoinFromAccounts(join as unknown as Record<string, unknown>);
  expect(handle.openJoinFromAccounts).toHaveBeenCalledTimes(0);

  setDocumentHidden(false);
  setDocumentHidden(false);
  await flushPromises();
  setDocumentHidden(true);
  setDocumentHidden(false);
  await flushPromises();
  expect(handle.openJoinFromAccounts).toHaveBeenCalledExactlyOnceWith(join);
  expect(toast).toHaveBeenCalledTimes(0);
  nav.destroy();
});

it('应用切离 Team 时使原导航失效，浏览器恢复不会再打开旧入组操作', async () => {
  const { nav, coordinator, handle, setDocumentHidden } = createCoordinatorHarness();

  setDocumentHidden(true);
  const opening = coordinator.openJoinFromAccounts(join as unknown as Record<string, unknown>);
  nav.activateTab('overview');
  coordinator.syncActivation();
  setDocumentHidden(false);
  await opening;
  expect(handle.openJoinFromAccounts).toHaveBeenCalledTimes(0);
  nav.destroy();
});

it('当前入组正在交付时，恢复和新导航等待原请求收尾并各交付一次', async () => {
  const { nav, coordinator, handle, setDocumentHidden, toast } = createCoordinatorHarness();
  let done!: () => void;
  vi.mocked(handle.openJoinFromAccounts).mockReturnValueOnce(
    new Promise<void>((resolve) => {
      done = resolve;
    }),
  );
  const first = coordinator.openJoinFromAccounts(join as unknown as Record<string, unknown>);
  await flushPromises();
  expect(handle.openJoinFromAccounts).toHaveBeenCalledExactlyOnceWith(join);

  setDocumentHidden(true);
  const next = { ...join, accountIds: ['9007199254740995'] };
  const second = coordinator.openJoinFromAccounts(next as unknown as Record<string, unknown>);
  setDocumentHidden(false);
  await flushPromises();
  expect(handle.openJoinFromAccounts).toHaveBeenCalledTimes(1);

  done();
  await Promise.all([first, second]);
  await flushPromises();
  expect(vi.mocked(handle.openJoinFromAccounts).mock.calls).toEqual([[join], [next]]);
  expect(toast).toHaveBeenCalledTimes(0);
  nav.destroy();
});
