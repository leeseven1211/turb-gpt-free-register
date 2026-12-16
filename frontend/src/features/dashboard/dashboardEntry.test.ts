import { flushPromises, mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import { createAppCoordinator } from '../../app/appCoordinator';
import { createCapabilitiesStore } from '../../app/capabilitiesStore';
import { createConsoleNavigation } from '../../app/navigation';
import DashboardPanel from '../../app/panels/DashboardPanel.vue';

afterEach(() => {
  document.body.innerHTML = '';
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it('总览面板不再接入查套餐批量预填回调，并把导航与配置跳转交给协调器', async () => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify({}), { headers: { 'Content-Type': 'application/json' } })),
  );
  const store = createCapabilitiesStore();
  const nav = createConsoleNavigation();
  const coordinator = createAppCoordinator({ nav, store, notify: vi.fn() });
  const openConfigSpy = vi.spyOn(coordinator, 'openConfigGroup').mockResolvedValue(undefined);

  const wrapper = mount(DashboardPanel, {
    props: { coordinator, store },
  });
  await flushPromises();
  const host = wrapper.findComponent({ name: 'LazyDomainHost' });
  const domainProps = host.props('componentProps') as { deps: Record<string, unknown> };
  expect(domainProps.deps).toBeDefined();
  expect(domainProps.deps).not.toHaveProperty('onBulkPlanCreate');

  (domainProps.deps.onConfig as (group: string) => void)('proxy');
  expect(openConfigSpy).toHaveBeenCalledWith('proxy');

  wrapper.findComponent({ name: 'LazyDomainHost' }).vm.$emit('navigate');
  wrapper.unmount();
  nav.destroy();
});

it('总览面板触发 navigate 事件时转发目标页签名称', () => {
  const store = createCapabilitiesStore();
  const nav = createConsoleNavigation();
  const coordinator = createAppCoordinator({ nav, store, notify: vi.fn() });
  const navigate = vi.fn();
  const wrapper = mount(DashboardPanel, {
    props: { coordinator, store, onNavigate: navigate },
  });
  const host = wrapper.findComponent({ name: 'LazyDomainHost' });
  const domainProps = host.props('componentProps') as { deps: { onNavigate(tab: string): void } };
  domainProps.deps.onNavigate('accounts');
  expect(navigate).toHaveBeenCalledExactlyOnceWith('accounts');
  wrapper.unmount();
  nav.destroy();
});
