import { defineComponent } from 'vue';
import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import { normalizeBulkNav } from '../../app/bulkTeamsBridge';
import LazyDomainHost from '../../app/panels/LazyDomainHost.vue';
import { createCapabilitiesStore } from '../../app/capabilitiesStore';
import { createAppCoordinator } from '../../app/appCoordinator';
import { createConsoleNavigation } from '../../app/navigation';

afterEach(() => {
  document.body.innerHTML = '';
  vi.restoreAllMocks();
});

it('批量导航规范化保留旧详情兼容字段与大 ID 并清理过时搜索分页参数', () => {
  expect(
    normalizeBulkNav({
      view: 'detail',
      batch_id: '9007199254740993',
      result_state: 'request_unknown',
      q: 'old',
      cursor: 'old-scope',
    }),
  ).toEqual({
    tab: 'bulk',
    view: 'detail',
    batch_id: '9007199254740993',
    result_state: 'failed',
  });
  expect(normalizeBulkNav({ view: 'detail', batch_id: 'bad-id' })).toEqual({
    tab: 'bulk',
    view: 'list',
  });
});

it('LazyDomainHost 加载失败后可重试加载并避免重复实例化', async () => {
  const Stub = defineComponent({ template: '<div data-bulk-stub>ok</div>' });
  const loader = vi
    .fn<() => Promise<{ default: typeof Stub }>>()
    .mockRejectedValueOnce(new Error('组件离线'))
    .mockResolvedValueOnce({ default: Stub });

  const wrapper = mount(LazyDomainHost, {
    props: { title: '批量任务', loader },
  });
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain('批量任务加载失败：组件离线');

  await wrapper.get('button').trigger('click');
  await flushPromises();
  expect(loader).toHaveBeenCalledTimes(2);
  expect(wrapper.find('[data-bulk-stub]').exists()).toBe(true);
  wrapper.unmount();
});

it('coordintor 并发等待同一域挂载只触发一次懒挂载并支持从账号页预填进入新建页', async () => {
  const nav = createConsoleNavigation();
  const store = createCapabilitiesStore();
  const notify = vi.fn();
  const coordinator = createAppCoordinator({ nav, store, notify });
  const first = coordinator.ensureDomain('bulk');
  const second = coordinator.ensureDomain('bulk');
  expect(coordinator.mounted.bulk).toBe(true);

  const handle = {
    setVisible: vi.fn(),
    activate: vi.fn().mockResolvedValue(undefined),
    navigationState: () => ({ tab: 'bulk' as const, view: 'list' as const }),
    restoreNavigation: vi.fn(),
    fromAccounts: vi.fn(),
  };
  coordinator.registerHandle('bulk', handle);
  const [a, b] = await Promise.all([first, second]);
  expect(a).toBe(handle);
  expect(b).toBe(handle);

  await coordinator.openBulkFromAccounts(true, {
    ids: ['17'],
    query: { schema_version: 1 },
  });
  expect(handle.fromAccounts).toHaveBeenCalledTimes(1);
  nav.destroy();
});
