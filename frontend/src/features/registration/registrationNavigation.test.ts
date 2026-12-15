import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { runInNewContext } from 'node:vm';
import { afterEach, expect, it, vi } from 'vitest';
import { readCommonHostSources } from '../../../tests/support/shared/legacyHostScriptsTestSupport';

const shell = readCommonHostSources()
  .map(({ source }) => source)
  .join('\n');
const config = readFileSync(resolve('../webui/static/js/pages/config/page.js'), 'utf8');
const template = readFileSync(resolve('../webui/templates/index.html'), 'utf8');

function declaration(source: string, start: string, end: string) {
  const begin = source.indexOf(start);
  if (begin < 0) throw new Error(`缺少源码入口 ${start}`);
  const finish = source.indexOf(end, begin);
  if (finish < 0) throw new Error(`缺少源码边界 ${start}`);
  return source.slice(begin, finish + end.length);
}

function navigationHarness(state: Record<string, unknown> = {}) {
  document.body.innerHTML = '<div id="tab-register" data-module-view="launch"></div>';
  const names = [
    'navigationModuleForTab',
    'normalizeNavigationState',
    'navigationHash',
    'parseNavigationHash',
    'historyNavigationState',
    'restoreModuleViewState',
  ];
  const code = [
    declaration(shell, 'const NAV_ALLOWED_TABS =', ';'),
    declaration(shell, 'const NAV_HISTORY_KEY =', ';'),
    declaration(shell, 'const MODULE_VIEW_META =', '\n};'),
    ...names.map((name) => declaration(shell, `function ${name}(`, '\n}')),
  ].join('\n');
  return runInNewContext(`${code}\n({${names.join(',')}});`, {
    document,
    localStorage,
    history: { state },
    location: { hash: '' },
    window: {},
  }) as {
    normalizeNavigationState(value: unknown): unknown;
    navigationHash(value: unknown): string;
    parseNavigationHash(hash: string): unknown;
    historyNavigationState(): unknown;
    restoreModuleViewState(): void;
  };
}

afterEach(() => {
  document.body.innerHTML = '';
  localStorage.clear();
});

it('注册启动页和任务中心使用各自的导航入口', () => {
  const navigation = navigationHarness({ gptConsoleNav: true, gptConsoleNavTab: 'tasks' });
  expect(navigation.navigationHash({ tab: 'tasks' })).toBe('#tasks');
  expect(navigation.parseNavigationHash('#tasks')).toEqual({ tab: 'tasks' });
  expect(navigation.historyNavigationState()).toEqual({ tab: 'tasks' });
  expect(navigation.parseNavigationHash('#register/launch')).toEqual({
    tab: 'register',
    module: 'register',
    view: 'launch',
  });
  expect(navigation.parseNavigationHash('#register/unknown')).toBeNull();
  expect(navigation.parseNavigationHash('#accounts/plus')).toEqual({
    tab: 'accounts',
    module: 'accounts',
    view: 'plus',
  });
});

it('注册菜单与默认视图都指向启动页', () => {
  const navigation = navigationHarness();
  navigation.restoreModuleViewState();
  expect(document.getElementById('tab-register')?.dataset.moduleView).toBe('launch');
  const menu = template.match(/data-module-subnav="register"[\s\S]*?<\/div>/)?.[0];
  expect(menu).toContain('data-view="launch"');
  expect(menu?.match(/data-view=/g)).toHaveLength(1);
});

it('配置页注册任务入口带类型筛选进入任务中心', () => {
  const open = vi.fn(),
    activateTab = vi.fn();
  const callback = declaration(config, 'onNavigateTasks(target) {', '\n          }');
  const navigate = runInNewContext(`({${callback}}).onNavigateTasks`, {
    document,
    activateTab,
    window: { TaskCenter: { open } },
  }) as (target: { registration?: boolean; types?: string[] }) => void;
  navigate({ registration: true });
  expect(open).toHaveBeenLastCalledWith({ filters: { type: 'registration,registration_resume' } });
  expect(activateTab).not.toHaveBeenCalled();
  navigate({ types: ['token_refresh', 'live_check'] });
  expect(open).toHaveBeenLastCalledWith({ filters: { type: 'token_refresh,live_check' } });
});
