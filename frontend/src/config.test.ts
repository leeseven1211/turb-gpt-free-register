import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import ConfigPanel from './app/panels/ConfigPanel.vue';
import { createConfigApi } from './api/config';

let wrapper: ReturnType<typeof mount> | undefined;
afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
  document.body.replaceChildren();
  localStorage.clear();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function setup(hidden = false) {
  vi.useFakeTimers();
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(hidden);
  const fetcher = vi.fn(async (input: string | URL | Request) => {
    const path = String(input);
    return new Response(
      JSON.stringify(
        path === '/api/config'
          ? [{ key: 'SYSTEM_FIELD', group: '通用配置', label: '通用字段', type: 'str', value: '' }]
          : path === '/api/maintenance/sentinel'
            ? { ok: true, running: true }
            : { items: [] },
      ),
      { headers: { 'Content-Type': 'application/json' } },
    );
  });
  vi.stubGlobal('fetch', fetcher);
  wrapper = mount(ConfigPanel, {
    attachTo: document.body,
    props: {
      api: createConfigApi(fetcher),
      onNavigateTasks: vi.fn(),
    },
  });
  return {
    fetcher,
    vm: wrapper.vm as unknown as { setVisible(value: boolean): void; load(): Promise<void> },
    polls: () => fetcher.mock.calls.filter(([path]) => path === '/api/maintenance/sentinel').length,
  };
}

it('the production panel suspends polling when the document is hidden and removes its listener on destroy', async () => {
  const { polls } = setup();
  await vi.dynamicImportSettled();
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
  wrapper!.unmount();
  wrapper = undefined;
  expect(remove).toHaveBeenCalledWith('visibilitychange', expect.any(Function));
  document.dispatchEvent(new Event('visibilitychange'));
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(2);
});

it('the production panel respects initial document visibility and keeps a departed page inactive', async () => {
  const { vm, polls } = setup(true);
  await vi.dynamicImportSettled();
  await flushPromises();
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(0);
  vm.setVisible(false);
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(false);
  document.dispatchEvent(new Event('visibilitychange'));
  await flushPromises();
  await vi.advanceTimersByTimeAsync(6000);
  expect(polls()).toBe(0);
  vm.setVisible(true);
  await flushPromises();
  expect(polls()).toBe(1);
});

it('the production panel forwards notify to config save and tool actions', async () => {
  const notify = vi.fn();
  const fetcher = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
    const path = String(input);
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
  wrapper = mount(ConfigPanel, {
    attachTo: document.body,
    props: { api: createConfigApi(fetcher), notify, onNavigateTasks: vi.fn() },
  });
  await vi.dynamicImportSettled();
  await flushPromises();
  expect(notify).not.toHaveBeenCalled();

  const input = wrapper.get<HTMLInputElement>('[data-key="SYSTEM_FIELD"]');
  await input.setValue('new');
  await flushPromises();
  await wrapper.get('.config-vue-savebar .primary').trigger('click');
  await flushPromises();
  expect(notify).toHaveBeenCalledWith(
    expect.stringContaining('配置已保存 · 数据库保存版本 42 · Worker 已应用'),
    { tone: 'success' },
  );
  expect(wrapper.find('.config-vue-savebar').exists()).toBe(false);
});
