import {
  MODULE_VIEW_META,
  NAV_HISTORY_KEY,
  navigationHash,
  navigationModuleForTab,
  normalizeNavigationState,
  parseNavigationHash,
  type ConsoleNavigationState,
  type ModuleWithViews,
} from './navigationTypes';

export function readHistoryNavigationState(win: Window): ConsoleNavigationState | null {
  const state = win.history.state as Record<string, unknown> | null;
  if (state?.[NAV_HISTORY_KEY]) {
    if (state.gptConsoleNavTab === 'bulk') {
      return normalizeNavigationState(
        (state.gptConsoleBulkNav as Record<string, unknown>) || { tab: 'bulk', view: 'list' },
      );
    }
    if (state.gptConsoleNavTab === 'teams') {
      return normalizeNavigationState(
        (state.gptConsoleTeamsNav as Record<string, unknown>) || { tab: 'teams', view: 'list' },
      );
    }
    return normalizeNavigationState({ tab: state.gptConsoleNavTab, view: state.gptConsoleNavView });
  }
  return parseNavigationHash(win.location.hash);
}

export function restoreSavedModuleViews(
  moduleViews: Record<ModuleWithViews, string>,
  storage: Pick<Storage, 'getItem' | 'setItem'>,
): void {
  for (const [mod, views] of Object.entries(MODULE_VIEW_META) as Array<
    [ModuleWithViews, Record<string, string>]
  >) {
    let saved = storage.getItem(`gpt_console_module_view_${mod}`);
    if (mod === 'outlook' && saved && saved !== 'list') {
      saved = 'list';
      storage.setItem('gpt_console_module_view_outlook', saved);
    }
    if (saved && views[saved]) moduleViews[mod] = saved;
  }
}

export function writeHistoryEntry(options: {
  win: Window;
  nav: ConsoleNavigationState;
  mode: 'push' | 'replace';
  overlay: boolean;
  onClearOverlay: () => void;
}): void {
  const { win, nav, mode, overlay, onClearOverlay } = options;
  const hash = navigationHash(nav);
  const rawState = (win.history.state as Record<string, unknown> | null) || {};
  const currentIndex = rawState[NAV_HISTORY_KEY] ? Number(rawState.gptConsoleNavIndex || 0) : 0;
  const nextState: Record<string, unknown> = {
    ...rawState,
    [NAV_HISTORY_KEY]: true,
    gptConsoleNavTab: nav.tab,
    gptConsoleNavView: nav.view || '',
    gptConsoleBulkNav: nav.tab === 'bulk' ? nav : null,
    gptConsoleTeamsNav: nav.tab === 'teams' ? nav : null,
    gptConsoleNavIndex: mode === 'push' ? currentIndex + 1 : currentIndex,
  };
  delete nextState.gptConsoleNavOverlay;
  onClearOverlay();
  win.history[mode === 'push' && !overlay ? 'pushState' : 'replaceState'](nextState, '', hash);
}

export function clearNonKeyboardSidebarFocus(doc: Document): void {
  const focused = (doc.activeElement as Element | null)?.closest?.(
    '.sidebar-nav button',
  ) as HTMLButtonElement | null;
  if (!focused) return;
  let keepFocus = false;
  try {
    keepFocus = Boolean(focused.matches?.(':focus-visible'));
  } catch {
    // 忽略不支持 :focus-visible 的测试环境。
  }
  if (!keepFocus) focused.blur?.();
}

export function computeCurrentState(options: {
  activeTab: string;
  moduleViews: Record<ModuleWithViews, string>;
  getBulkState?: () => Record<string, unknown> | null;
  getTeamsState?: () => Record<string, unknown> | null;
}): ConsoleNavigationState {
  const tab = options.activeTab;
  if (tab === 'bulk') {
    const bulk = options.getBulkState?.();
    if (bulk) return normalizeNavigationState(bulk);
  }
  if (tab === 'teams') {
    const teams = options.getTeamsState?.();
    if (teams) return normalizeNavigationState(teams);
  }
  const mod = navigationModuleForTab(tab);
  return normalizeNavigationState({ tab, view: mod ? options.moduleViews[mod] : undefined });
}

export function applyResolvedNavigationState(options: {
  raw: Record<string, unknown> | ConsoleNavigationState;
  activeTab: string;
  moduleViews: Record<ModuleWithViews, string>;
  storage: Pick<Storage, 'setItem'>;
  restoreBulkState?: (nav: ConsoleNavigationState) => void;
  restoreTeamsState?: (nav: ConsoleNavigationState) => void;
  closeDialogs: () => void;
  activateTab: (tab: string, persist: boolean, historyMode: 'none') => void;
  updateBackButton: () => void;
}): void {
  const nav = normalizeNavigationState(options.raw as Record<string, unknown>);
  if (nav.tab === 'bulk') options.restoreBulkState?.(nav);
  if (nav.tab === 'teams') options.restoreTeamsState?.(nav);
  if (nav.module && nav.view) {
    if (options.moduleViews[nav.module] !== nav.view && nav.tab === options.activeTab) options.closeDialogs();
    options.moduleViews[nav.module] = nav.view;
    options.storage.setItem(`gpt_console_module_view_${nav.module}`, nav.view);
  }
  options.activateTab(nav.tab, true, 'none');
  options.updateBackButton();
}
