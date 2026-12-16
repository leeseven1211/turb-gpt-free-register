import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import BulkPageShell from './BulkPageShell.vue';
import { createBulkApi } from '../../api/bulk';
import { createBulkIntent } from './useBulkIntent';
import { createAccountQueryAdapter } from '../accounts/queryAdapter';
import { realAdapter } from '../../../tests/support/accounts/uiTestSupport';

let wrapper: ReturnType<typeof mount> | undefined;
afterEach(() => {
  wrapper?.unmount();
  wrapper = undefined;
  document.body.innerHTML = '';
  vi.unstubAllGlobals();
});

it('BulkPageShell 挂载单个根容器且销毁后允许重新挂载而不残留实例', async () => {
  vi.stubGlobal('fetch', vi.fn());
  const api = createBulkApi();
  const intents = createBulkIntent(api, window.sessionStorage, () => 'bulk-entry-test');
  const deps = {
    api,
    intents,
    storage: window.sessionStorage,
    adapter: createAccountQueryAdapter(realAdapter()),
    callbacks: {
      navigate: vi.fn(),
      updateNavigation: vi.fn(),
      notify: vi.fn(),
      formatDateTime: String,
      openTask: vi.fn(),
    },
    onNavigation: vi.fn(),
    isVisible: () => true,
    now: Date.now,
  };
  wrapper = mount(BulkPageShell, { attachTo: document.body, props: { deps } });
  await flushPromises();
  expect(document.querySelectorAll('[data-bulk-vue]')).toHaveLength(1);
  expect(fetch).not.toHaveBeenCalled();

  wrapper.unmount();
  wrapper = mount(BulkPageShell, { attachTo: document.body, props: { deps } });
  await flushPromises();
  expect(document.querySelectorAll('[data-bulk-vue]')).toHaveLength(1);
});
