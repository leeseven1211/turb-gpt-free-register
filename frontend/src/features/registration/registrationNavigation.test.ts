import { mount } from '@vue/test-utils';
import { afterEach, expect, it, vi } from 'vitest';
import { createCapabilitiesStore } from '../../app/capabilitiesStore';
import { createAppCoordinator } from '../../app/appCoordinator';
import { createConsoleNavigation } from '../../app/navigation';
import { navigationHash, parseNavigationHash } from '../../app/navigationTypes';
import SidebarNav from '../../app/SidebarNav.vue';

afterEach(() => {
  document.body.innerHTML = '';
  localStorage.clear();
});

it('注册启动页和任务中心使用各自的导航入口', () => {
  expect(navigationHash({ tab: 'tasks' })).toBe('#tasks');
  expect(parseNavigationHash('#tasks')).toEqual({ tab: 'tasks' });
  expect(parseNavigationHash('#register/launch')).toEqual({
    tab: 'register',
    module: 'register',
    view: 'launch',
  });
  expect(parseNavigationHash('#register/unknown')).toBeNull();
  expect(parseNavigationHash('#accounts/plus')).toEqual({
    tab: 'accounts',
    module: 'accounts',
    view: 'plus',
  });
});

it('注册菜单与默认视图都指向启动页', () => {
  const nav = createConsoleNavigation();
  nav.initialize();
  expect(nav.moduleViews.register).toBe('launch');
  const wrapper = mount(SidebarNav, {
    props: {
      activeTab: nav.activeTab.value,
      moduleViews: { ...nav.moduleViews },
      bulkView: 'list',
      configDirtyCount: 0,
    },
  });
  const menu = wrapper.get('[data-module-subnav="register"]');
  const buttons = menu.findAll('[data-view]');
  expect(buttons).toHaveLength(1);
  expect(buttons[0]!.attributes('data-view')).toBe('launch');
  nav.destroy();
  wrapper.unmount();
});

it('配置页注册任务入口带类型筛选进入任务中心', async () => {
  const nav = createConsoleNavigation();
  const store = createCapabilitiesStore();
  const coordinator = createAppCoordinator({ nav, store, notify: vi.fn() });
  const open = vi.fn().mockResolvedValue(undefined);
  coordinator.registerHandle('tasks', {
    open,
    setVisible: vi.fn(),
    refresh: vi.fn().mockResolvedValue(undefined),
    closeDetail: vi.fn(),
  });
  const typesFor = (target: { registration?: boolean; types?: string[] }) =>
    (target.registration ? ['registration', 'registration_resume'] : target.types || []).join(',');

  await coordinator.openTasks({ filters: { type: typesFor({ registration: true }) } });
  expect(open).toHaveBeenLastCalledWith({ filters: { type: 'registration,registration_resume' } });
  expect(nav.activeTab.value).toBe('tasks');

  await coordinator.openTasks({ filters: { type: typesFor({ types: ['token_refresh', 'live_check'] }) } });
  expect(open).toHaveBeenLastCalledWith({ filters: { type: 'token_refresh,live_check' } });
  nav.destroy();
});
