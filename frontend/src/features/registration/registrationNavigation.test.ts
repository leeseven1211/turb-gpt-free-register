import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {runInNewContext} from 'node:vm';
import {afterEach, expect, it, vi} from 'vitest';
import {readCommonHostSources} from '../../shared/legacyHostScriptsTestSupport';

const shell = readCommonHostSources().map(({source}) => source).join('\n');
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
  const names = ['navigationModuleForTab', 'normalizeNavigationState', 'navigationHash',
    'parseNavigationHash', 'historyNavigationState', 'restoreModuleViewState'];
  const code = [
    declaration(shell, 'const NAV_ALLOWED_TABS =', ';'),
    declaration(shell, 'const NAV_HISTORY_KEY =', ';'),
    declaration(shell, 'const MODULE_VIEW_META =', '\n};'),
    ...names.map(name => declaration(shell, `function ${name}(`, '\n}')),
  ].join('\n');
  return runInNewContext(`${code}\n({${names.join(',')}});`, {
    document, localStorage, history: {state}, location: {hash: ''}, window: {},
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

it('旧注册记录 URL 和历史记录归到任务中心，注册启动入口保持可用', () => {
  const navigation = navigationHarness({gptConsoleNav: true, gptConsoleNavTab: 'register', gptConsoleNavView: 'tasks'});
  expect(navigation.normalizeNavigationState({tab: 'register', view: 'tasks'})).toEqual({tab: 'tasks'});
  expect(navigation.navigationHash({tab: 'register', view: 'tasks'})).toBe('#tasks');
  expect(navigation.parseNavigationHash('#register/tasks')).toEqual({tab: 'tasks'});
  expect(navigation.historyNavigationState()).toEqual({tab: 'tasks'});
  expect(navigation.parseNavigationHash('#register/launch')).toEqual({tab: 'register', module: 'register', view: 'launch'});
  expect(navigation.parseNavigationHash('#register/unknown')).toBeNull();
  expect(navigation.parseNavigationHash('#accounts/plus')).toEqual({tab: 'accounts', module: 'accounts', view: 'plus'});
});

it('保存的旧注册记录视图迁回启动页，菜单移除注册记录', () => {
  localStorage.setItem('gpt_console_module_view_register', 'tasks');
  const navigation = navigationHarness();
  navigation.restoreModuleViewState();
  expect(localStorage.getItem('gpt_console_module_view_register')).toBe('launch');
  expect(document.getElementById('tab-register')?.dataset.moduleView).toBe('launch');
  const menu = template.match(/data-module-subnav="register"[\s\S]*?<\/div>/)?.[0];
  expect(menu).toContain('data-view="launch"');
  expect(menu).not.toContain('data-view="tasks"');
});

it('配置页注册任务入口带类型筛选进入任务中心', () => {
  const open = vi.fn(), setView = vi.fn(), load = vi.fn(), activateTab = vi.fn();
  const callback = declaration(config, 'onNavigateTasks(target) {', '\n          }');
  const navigate = runInNewContext(`({${callback}}).onNavigateTasks`, {
    document, activateTab, window: {TaskCenter: {open}, RegistrationPage: {setView, load}},
  }) as (target: {registration?: boolean; types?: string[]}) => void;
  navigate({registration: true});
  expect(open).toHaveBeenLastCalledWith({filters: {type: 'registration,registration_resume'}});
  expect(setView).not.toHaveBeenCalled();
  expect(load).not.toHaveBeenCalled();
  expect(activateTab).not.toHaveBeenCalled();
  navigate({types: ['token_refresh', 'live_check']});
  expect(open).toHaveBeenLastCalledWith({filters: {type: 'token_refresh,live_check'}});
});

it('旧注册页面桥的任务视图调用进入任务中心，启动视图继续交给注册页', () => {
  const open = vi.fn(), setView = vi.fn();
  const window = {TaskCenter: {open}, createPageBridge: () => ({setView})} as Record<string, any>;
  const bridge = readFileSync(resolve('../webui/static/js/pages/registration/page.js'), 'utf8');
  runInNewContext(bridge, {window});
  window.RegistrationPage.setView('tasks');
  expect(open).toHaveBeenCalledExactlyOnceWith({filters: {type: 'registration,registration_resume'}});
  expect(setView).not.toHaveBeenCalled();
  window.RegistrationPage.setView('launch');
  expect(setView).toHaveBeenCalledExactlyOnceWith('launch');
});
