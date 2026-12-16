import { afterEach, beforeEach, vi } from 'vitest';
import { request } from '../../api/client';
import { createAccountActions, type AccountActionDependencies } from './actions';
import type { AccountQueuedDependencies } from './queuedActions';
import type { AccountActionContext, AccountViewRow } from './useAccounts';
import { realAdapter } from '../../../tests/support/accounts/uiTestSupport';

export const fetchMock = vi.fn<typeof fetch>();
export const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });
export const receipt = (extra: Record<string, unknown> = {}) => ({
  ok: true,
  started_count: 1,
  started: [{ id: 7, email: 'seven@test' }],
  busy_count: 0,
  busy: [],
  failed_count: 0,
  failed: [],
  skipped_count: 0,
  skipped: [],
  ...extra,
});
export function context(ids = ['7', '11'], rows: AccountViewRow[] = []): AccountActionContext {
  return {
    accountIds: ids,
    expectedEmails: { '7': 'seven@test', '11': 'eleven@test' },
    querySnapshot: realAdapter().normalize(),
    archived: '0',
    rowHints: rows,
  };
}
export function setup(
  overrides: Partial<AccountQueuedDependencies> = {},
  baseOverrides: Partial<AccountActionDependencies> = {},
) {
  const queued: AccountQueuedDependencies = {
    refresh: async () => {},
    pollStatuses: async () => true,
    refreshSummary: () => {},
    operationWorkers: () => 50,
    configuredLiveCheckDriver: () => 'protocol',
    readConfig: async () => [],
    fallbackConfig: () => [],
    openLiveLog: () => {},
    openAccountTaskLog: () => {},
    openTasks: () => {},
    isOwnerActive: () => true,
    ...overrides,
  };
  const q = {
    ...queued,
    refresh: vi.fn(queued.refresh),
    pollStatuses: vi.fn(queued.pollStatuses),
    refreshSummary: vi.fn(queued.refreshSummary),
    readConfig: vi.fn(queued.readConfig),
    fallbackConfig: vi.fn(queued.fallbackConfig),
    openLiveLog: vi.fn(queued.openLiveLog),
    openAccountTaskLog: vi.fn(queued.openAccountTaskLog),
    openTasks: vi.fn(queued.openTasks),
    isOwnerActive: vi.fn(queued.isOwnerActive),
  };
  const restore = vi.fn(),
    label = vi.fn();
  const defaults: AccountActionDependencies = {
    request,
    notify: () => {},
    confirm: () => true,
    clipboard: async () => true,
    downloadBlob() {},
    downloadUrl() {},
    now: () => new Date(),
    schedule: (callback, delay) => setTimeout(callback, delay),
    reloadCodex() {},
    beginBusy: () => restore,
    canInvoke: () => true,
    queued: q,
    ...baseOverrides,
  };
  const deps = {
    ...defaults,
    notify: vi.fn(defaults.notify),
    confirm: vi.fn(defaults.confirm),
    beginBusy: vi.fn(defaults.beginBusy),
  };
  return { actions: createAccountActions(deps), q, deps, restore, label };
}
export function body(index = 0) {
  return JSON.parse(fetchMock.mock.calls[index]![1]!.body as string);
}
export function messages(h: ReturnType<typeof setup>) {
  return h.deps.notify.mock.calls.flat().join(' ');
}
beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal('fetch', fetchMock);
  fetchMock.mockReset();
  sessionStorage.clear();
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  sessionStorage.clear();
});
