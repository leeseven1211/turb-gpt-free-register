import { flushPromises } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import { mountConfig } from './config';

let mounted: ReturnType<typeof mountConfig> | undefined;
afterEach(() => {
  mounted?.destroy();
  mounted = undefined;
  document.body.replaceChildren();
  localStorage.clear();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function setup(hidden = false) {
  vi.useFakeTimers();
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(hidden);
  const fetcher = vi.fn(
    async (path: string) =>
      new Response(
        JSON.stringify(
          path === '/api/config'
            ? [{ key: 'SYSTEM_FIELD', group: '通用配置', label: '通用字段', type: 'str', value: '' }]
            : path === '/api/maintenance/sentinel'
              ? { ok: true, running: true }
              : { items: [] },
        ),
        { headers: { 'Content-Type': 'application/json' } },
      ),
  );
  vi.stubGlobal('fetch', fetcher);
  const element = document.createElement('div');
  document.body.append(element);
  mounted = mountConfig(element, { onSavedFields() {}, onNavigateTasks() {} });
  return {
    fetcher,
    polls: () => fetcher.mock.calls.filter(([path]) => path === '/api/maintenance/sentinel').length,
  };
}

it('the production mount suspends polling when the document is hidden and removes its listener on destroy', async () => {
  const { polls } = setup();
  await flushPromises();
  expect(polls()).toBe(1);
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(true);
  document.dispatchEvent(new Event('visibilitychange'));
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(1);
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(false);
  document.dispatchEvent(new Event('visibilitychange'));
  await flushPromises();
  expect(polls()).toBe(2);
  const remove = vi.spyOn(document, 'removeEventListener');
  mounted!.destroy();
  mounted = undefined;
  expect(remove).toHaveBeenCalledWith('visibilitychange', expect.any(Function));
  document.dispatchEvent(new Event('visibilitychange'));
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(2);
});

it('the production mount respects initial document visibility and keeps a departed page inactive', async () => {
  const { polls } = setup(true);
  await flushPromises();
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(0);
  mounted!.setVisible(false);
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(false);
  document.dispatchEvent(new Event('visibilitychange'));
  await flushPromises();
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(0);
  mounted!.setVisible(true);
  await flushPromises();
  expect(polls()).toBe(1);
});

it('the production mount forwards notify to config save and tool actions', async () => {
  const notify = vi.fn();
  const fetcher = vi.fn(async (path: string, init?: RequestInit) => {
    if (path === '/api/config' && init?.method === 'POST') {
      return new Response(
        JSON.stringify({
          ok: true,
          updated: ['SYSTEM_FIELD'],
          persisted_db_revision: 42,
          worker_application: { state: 'applied' },
        }),
        { headers: { 'Content-Type': 'application/json' } },
      );
    }
    if (path === '/api/config') {
      return new Response(
        JSON.stringify([
          { key: 'SYSTEM_FIELD', group: '通用配置', label: '通用字段', type: 'str', value: 'old' },
        ]),
        { headers: { 'Content-Type': 'application/json' } },
      );
    }
    if (path === '/api/maintenance/sentinel') {
      return new Response(JSON.stringify({ ok: true, running: false }), {
        headers: { 'Content-Type': 'application/json' },
      });
    }
    return new Response(JSON.stringify({ items: [] }), { headers: { 'Content-Type': 'application/json' } });
  });
  vi.stubGlobal('fetch', fetcher);
  const element = document.createElement('div');
  document.body.append(element);
  mounted = mountConfig(element, { notify, onSavedFields() {}, onNavigateTasks() {} });
  await mounted.load();
  await flushPromises();
  expect(notify).not.toHaveBeenCalled();

  const input = element.querySelector<HTMLInputElement>('[data-key="SYSTEM_FIELD"]')!;
  input.value = 'new';
  input.dispatchEvent(new Event('input', { bubbles: true }));
  await flushPromises();
  element.querySelector<HTMLButtonElement>('.config-vue-savebar .primary')!.click();
  await flushPromises();
  expect(notify).toHaveBeenCalledWith(
    expect.stringContaining('配置已保存 · 数据库保存版本 42 · Worker 已应用'),
    { tone: 'success' },
  );
  expect(element.querySelector('.config-vue-savebar')).toBeNull();
});
