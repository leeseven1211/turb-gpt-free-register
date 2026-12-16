import { computed, reactive, ref, readonly } from 'vue';
import {
  MODULE_VIEW_META,
  NAV_ALLOWED_TABS,
  NAV_HISTORY_KEY,
  TAB_META,
  navigationHash,
  navigationModuleForTab,
  parseNavigationHash,
  type ConsoleNavigationState,
  type ConsoleTab,
  type ModuleWithViews,
} from './navigationTypes';
import {
  applyResolvedNavigationState,
  clearNonKeyboardSidebarFocus,
  computeCurrentState,
  readHistoryNavigationState,
  restoreSavedModuleViews,
  writeHistoryEntry,
} from './navigationHistory';
import {
  bindOverlayListeners,
  containVerticalScroll,
  createOverlayManager,
  lockSidebarScroll,
} from './navigationOverlay';

export { containVerticalScroll };

export interface NavigationBridgeHooks {
  getBulkState?: () => Record<string, unknown> | null;
  restoreBulkState?: (nav: ConsoleNavigationState) => void;
  getTeamsState?: () => Record<string, unknown> | null;
  restoreTeamsState?: (nav: ConsoleNavigationState) => void;
  closeDialogs?: () => void;
  closeTaskDetail?: () => void;
  syncExternalModalLock?: () => void;
  onActivate?: (state: { tab: ConsoleTab; moduleViews: Record<ModuleWithViews, string> }) => void;
}

export interface ConsoleNavigationHostOptions {
  doc?: Document;
  win?: Window & { navigation?: { canGoBack?: boolean } };
  storage?: Pick<Storage, 'getItem' | 'setItem'>;
  hooks?: NavigationBridgeHooks;
}

export function createConsoleNavigation(options: ConsoleNavigationHostOptions = {}) {
  const doc = options.doc ?? document;
  const win = options.win ?? (window as Window & { navigation?: { canGoBack?: boolean } });
  const storage = options.storage ?? localStorage;
  const hooks = options.hooks ?? {};

  const activeTab = ref<ConsoleTab>('overview');
  const sidebarOpen = ref(false);
  const canGoBack = ref(false);
  const moduleViews = reactive<Record<ModuleWithViews, string>>({
    register: 'launch',
    accounts: 'active',
    codex: 'active',
    outlook: 'list',
    'proxy-traffic': 'pool',
  });

  let historyBound = false;
  let releaseSidebarScroll: (() => void) | null = null;
  let unbindListeners: (() => void) | null = null;

  const pageMeta = computed(() => {
    const tab = activeTab.value;
    const mod = navigationModuleForTab(tab);
    const meta = TAB_META[tab];
    const currentView = mod ? moduleViews[mod] : '';
    const description = (mod ? MODULE_VIEW_META[mod]?.[currentView] : undefined) ?? meta.description;
    return { title: meta.title, description };
  });

  function updateBackButton(): void {
    const index = Number((win.history.state as Record<string, unknown> | null)?.gptConsoleNavIndex || 0);
    const disabled = overlayMgr.hasPendingReturn() || (index <= 0 && !overlayMgr.isOverlayEntry());
    canGoBack.value = !disabled;
    const button = doc.getElementById('navHistoryBack') as HTMLButtonElement | null;
    if (button) button.disabled = disabled;
  }

  const overlayMgr = createOverlayManager({
    doc,
    win,
    historyKey: NAV_HISTORY_KEY,
    isHistoryBound: () => historyBound,
    onRecordHistory: (mode) => recordNavigationHistory(mode),
    onUpdateBackButton: updateBackButton,
  });

  function currentNavigationState(): ConsoleNavigationState {
    return computeCurrentState({
      activeTab: activeTab.value,
      moduleViews,
      getBulkState: hooks.getBulkState,
      getTeamsState: hooks.getTeamsState,
    });
  }

  function closeDialogsForNavigation(): void {
    overlayMgr.cancelChoiceDialog();
    hooks.closeDialogs?.();
  }

  function closeMobileSidebar(): void {
    if (!doc.body.classList.contains('sidebar-open')) return;
    doc.body.classList.remove('sidebar-open');
    sidebarOpen.value = false;
    doc.getElementById('mobileNavToggle')?.setAttribute('aria-expanded', 'false');
    releaseSidebarScroll?.();
    releaseSidebarScroll = null;
    queueMicrotask(overlayMgr.syncOverlay);
  }

  function toggleMobileSidebar(): void {
    if (doc.body.classList.contains('sidebar-open')) {
      closeMobileSidebar();
      return;
    }
    if (!overlayMgr.isMobileViewport() || doc.body.matches('.modal-open, .em-native-dialog-lock')) return;
    overlayMgr.beginOverlay();
    releaseSidebarScroll = lockSidebarScroll(doc, win);
    doc.body.classList.add('sidebar-open');
    sidebarOpen.value = true;
    doc.getElementById('mobileNavToggle')?.setAttribute('aria-expanded', 'true');
  }

  function recordNavigationHistory(mode: 'push' | 'replace' = 'push'): void {
    if (overlayMgr.hasPendingReturn()) {
      overlayMgr.setPendingMode(mode);
      return;
    }
    const nav = currentNavigationState();
    const hash = navigationHash(nav);
    const current = readHistoryNavigationState(win);
    const overlay = overlayMgr.isOverlayEntry();
    if (
      (mode === 'push' || overlay) &&
      current &&
      JSON.stringify(current) === JSON.stringify(nav) &&
      win.location.hash === hash
    ) {
      updateBackButton();
      return;
    }
    if (overlay && mode === 'replace' && historyBound) {
      overlayMgr.returnFromOverlay(mode);
      return;
    }
    writeHistoryEntry({ win, nav, mode, overlay, onClearOverlay: overlayMgr.clearOverlay });
    updateBackButton();
  }

  function activateTab(
    rawTab: string,
    persist = true,
    historyMode: 'push' | 'replace' | 'none' = persist ? 'push' : 'none',
  ): void {
    const tab: ConsoleTab = NAV_ALLOWED_TABS.includes(rawTab as ConsoleTab)
      ? (rawTab as ConsoleTab)
      : 'overview';
    if (tab !== activeTab.value) closeDialogsForNavigation();
    clearNonKeyboardSidebarFocus(doc);
    activeTab.value = tab;
    if (tab === 'accounts' && moduleViews.accounts === 'tasks') {
      const saved = storage.getItem('gpt_console_module_view_accounts');
      moduleViews.accounts = saved && Object.hasOwn(MODULE_VIEW_META.accounts, saved) ? saved : 'active';
    }
    hooks.syncExternalModalLock?.();
    doc.title = `${pageMeta.value.title} · Turb Console`;
    closeMobileSidebar();
    if (persist) storage.setItem('gpt_console_active_tab', tab);
    hooks.onActivate?.({ tab, moduleViews: { ...moduleViews } });
    if (historyMode === 'push' || historyMode === 'replace') recordNavigationHistory(historyMode);
    else updateBackButton();
  }

  function setModuleView(
    moduleName: ModuleWithViews,
    view: string,
    persist = true,
    historyMode: 'push' | 'replace' | 'none' = 'push',
  ): void {
    if (MODULE_VIEW_META[moduleName]?.[view] === undefined) return;
    if (moduleViews[moduleName] !== view) closeDialogsForNavigation();
    moduleViews[moduleName] = view;
    hooks.syncExternalModalLock?.();
    if (persist) storage.setItem(`gpt_console_module_view_${moduleName}`, view);
    if (activeTab.value !== moduleName) {
      activateTab(moduleName, persist, historyMode);
      return;
    }
    closeMobileSidebar();
    hooks.onActivate?.({ tab: activeTab.value, moduleViews: { ...moduleViews } });
    if (historyMode === 'push' || historyMode === 'replace') recordNavigationHistory(historyMode);
    else updateBackButton();
  }

  function applyNavigationState(raw: Record<string, unknown> | ConsoleNavigationState): void {
    applyResolvedNavigationState({
      raw,
      activeTab: activeTab.value,
      moduleViews,
      storage,
      restoreBulkState: hooks.restoreBulkState,
      restoreTeamsState: hooks.restoreTeamsState,
      closeDialogs: closeDialogsForNavigation,
      activateTab,
      updateBackButton,
    });
  }

  function restoreNavigationHistory(): void {
    const { prev, pending } = overlayMgr.consumeOverlaySnapshot();
    const state = win.history.state as Record<string, unknown> | null;
    if (
      prev &&
      !overlayMgr.isOverlayEntry() &&
      state?.[NAV_HISTORY_KEY] &&
      prev.hash === win.location.hash &&
      prev.index === state.gptConsoleNavIndex
    ) {
      if (pending) {
        if (pending.mode === 'push' || pending.mode === 'replace') recordNavigationHistory(pending.mode);
        overlayMgr.syncOverlay();
      } else if (!overlayMgr.cancelChoiceDialog()) {
        closeMobileSidebar();
        if (doc.querySelector('dialog.tc-detail-dialog[open]')) hooks.closeTaskDetail?.();
      }
      updateBackButton();
      return;
    }
    if (!overlayMgr.isOverlayEntry() || win.location.hash !== navigationHash(currentNavigationState())) {
      applyNavigationState(readHistoryNavigationState(win) || { tab: 'overview' });
    }
    if (overlayMgr.isOverlayEntry()) overlayMgr.syncOverlay();
  }

  function initialize(fallbackTab?: string): void {
    restoreSavedModuleViews(moduleViews, storage);
    const resolvedFallback = fallbackTab || storage.getItem('gpt_console_active_tab') || 'overview';
    const fromLocation = parseNavigationHash(win.location.hash);
    if (fromLocation) applyNavigationState(fromLocation);
    else activateTab(resolvedFallback, false, 'none');
    recordNavigationHistory('replace');
    if (historyBound) return;
    historyBound = true;
    const stopOverlayListeners = bindOverlayListeners({
      doc,
      win,
      mobileViewport: overlayMgr.mobileViewport,
      onPopState: restoreNavigationHistory,
      onExitMobile: closeMobileSidebar,
      onSyncOverlay: overlayMgr.syncOverlay,
    });
    unbindListeners = () => {
      stopOverlayListeners();
      historyBound = false;
    };
    overlayMgr.syncOverlay();
  }

  function goBack(): void {
    if (canGoBack.value) win.history.back();
  }

  function destroy(): void {
    releaseSidebarScroll?.();
    releaseSidebarScroll = null;
    unbindListeners?.();
    unbindListeners = null;
  }

  return {
    activeTab: readonly(activeTab),
    moduleViews: readonly(moduleViews),
    sidebarOpen: readonly(sidebarOpen),
    canGoBack: readonly(canGoBack),
    pageMeta,
    initialize,
    activateTab,
    setModuleView,
    toggleMobileSidebar,
    closeMobileSidebar,
    recordNavigationHistory,
    goBack,
    restoreModuleViewState: () => restoreSavedModuleViews(moduleViews, storage),
    closeDialogsForNavigation,
    destroy,
  };
}

export type ConsoleNavigation = ReturnType<typeof createConsoleNavigation>;
