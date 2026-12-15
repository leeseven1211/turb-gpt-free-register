// @vitest-environment jsdom
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { flushPromises } from '@vue/test-utils';
import { expect, it, vi } from 'vitest';
import type { AccountsJoinRequestPayload } from './contracts';

const script = readFileSync(resolve('../webui/static/js/pages/teams/page.js'), 'utf8');
type Adapter = {
  activate(): Promise<void>;
  setVisible(value: boolean): void;
  openJoinFromAccounts(payload: AccountsJoinRequestPayload): Promise<void>;
};

async function mountBridge() {
  const tab = document.createElement('section');
  const root = document.createElement('div');
  root.dataset.moduleUrl = '/teams.js';
  tab.append(root);
  const style = document.createElement('link');
  const elements: Record<string, HTMLElement> = {
    'tab-teams': tab,
    'teams-page-root': root,
    'task-center-style': style,
  };
  const visibilityEvents = new EventTarget();
  let hidden = false;
  const hostDocument = {
    get hidden() {
      return hidden;
    },
    getElementById: (id: string) => elements[id] ?? null,
    addEventListener: visibilityEvents.addEventListener.bind(visibilityEvents),
  };
  const instance = {
    setVisible: vi.fn<(visible: boolean) => void>(),
    closeDialogs: vi.fn(),
    openJoinFromAccounts: vi.fn<(payload: AccountsJoinRequestPayload) => void | Promise<void>>(),
  };
  const browser: { TeamsPage?: Adapter } = {};
  const run = new Function(
    'window',
    'document',
    'loadModule',
    'activateTab',
    'showToast',
    script.replace('import(root.dataset.moduleUrl)', 'loadModule(root.dataset.moduleUrl)'),
  );
  const loadModule = vi.fn().mockResolvedValue({ mountTeams: () => instance });
  const toast = vi.fn();
  run(browser, hostDocument, loadModule, vi.fn(), toast);
  const page = browser.TeamsPage!;
  await page.activate();
  expect(loadModule).toHaveBeenCalledExactlyOnceWith('/teams.js');
  instance.setVisible.mockClear();

  function setDocumentHidden(value: boolean): void {
    hidden = value;
    visibilityEvents.dispatchEvent(new Event('visibilitychange'));
  }

  return { page, instance, setDocumentHidden, tab, toast };
}

const join: AccountsJoinRequestPayload = {
  mode: 'explicit',
  accountIds: ['9007199254740993'],
  expectedEmails: {},
  targetTeamId: '7',
};

it('浏览器标签隐藏和恢复同步给 Vue，恢复时仍检查应用页签是否激活', async () => {
  const { page, instance, tab, setDocumentHidden } = await mountBridge();

  setDocumentHidden(true);
  expect(instance.setVisible.mock.calls).toEqual([[false]]);
  expect(instance.closeDialogs).toHaveBeenCalledExactlyOnceWith({ preserveCandidate: true });
  setDocumentHidden(false);
  expect(instance.setVisible.mock.calls).toEqual([[false], [true]]);
  page.setVisible(false);
  expect(instance.closeDialogs).toHaveBeenLastCalledWith(undefined);
  setDocumentHidden(true);
  setDocumentHidden(false);
  expect(instance.setVisible.mock.lastCall).toEqual([false]);

  tab.classList.add('hidden');
  await page.activate();
  expect(instance.setVisible.mock.lastCall).toEqual([false]);
  tab.classList.remove('hidden');
  page.setVisible(true);
  expect(instance.setVisible.mock.lastCall).toEqual([true]);
});

it('可见性切换阻止派发时保留待交付入组操作，重复恢复只打开一次', async () => {
  const { page, instance, setDocumentHidden, toast } = await mountBridge();

  const open = page.openJoinFromAccounts(join);
  setDocumentHidden(true);
  await open;
  expect(instance.openJoinFromAccounts).toHaveBeenCalledTimes(0);

  setDocumentHidden(false);
  setDocumentHidden(false);
  await flushPromises();
  setDocumentHidden(true);
  setDocumentHidden(false);
  await flushPromises();
  expect(instance.openJoinFromAccounts).toHaveBeenCalledExactlyOnceWith(join);
  expect(toast).toHaveBeenCalledTimes(0);
});

it('应用切离 Team 时使原导航失效，浏览器恢复不会再打开旧入组操作', async () => {
  const { page, instance, setDocumentHidden } = await mountBridge();

  setDocumentHidden(true);
  await page.openJoinFromAccounts(join);
  page.setVisible(false);
  setDocumentHidden(false);
  await page.activate();
  expect(instance.openJoinFromAccounts).toHaveBeenCalledTimes(0);
});

it('当前入组正在交付时，恢复和新导航等待原请求收尾并各交付一次', async () => {
  const { page, instance, setDocumentHidden, toast } = await mountBridge();
  let done!: () => void;
  instance.openJoinFromAccounts.mockReturnValueOnce(
    new Promise<void>((resolve) => {
      done = resolve;
    }),
  );
  const first = page.openJoinFromAccounts(join);
  await flushPromises();
  expect(instance.openJoinFromAccounts).toHaveBeenCalledExactlyOnceWith(join);

  setDocumentHidden(true);
  const next = { ...join, accountIds: ['9007199254740995'] };
  const second = page.openJoinFromAccounts(next);
  setDocumentHidden(false);
  await flushPromises();
  expect(instance.openJoinFromAccounts).toHaveBeenCalledTimes(1);

  done();
  await Promise.all([first, second]);
  await flushPromises();
  expect(instance.openJoinFromAccounts.mock.calls).toEqual([[join], [next]]);
  expect(toast).toHaveBeenCalledTimes(0);
});
