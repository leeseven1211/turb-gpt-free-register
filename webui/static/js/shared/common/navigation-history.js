function navigationModuleForTab(tab) {
  return ['register', 'accounts', 'codex', 'outlook', 'proxy-traffic'].includes(tab) ? tab : null;
}

function normalizeNavigationState(raw) {
  const tab = NAV_ALLOWED_TABS.includes(raw?.tab) ? raw.tab : 'overview';
  if (tab === 'register' && raw?.view === 'tasks') return {tab: 'tasks'};
  if (tab === 'bulk') {
    const nav = {tab, view: ['list','create','detail'].includes(raw?.view) ? raw.view : 'list'};
    for (const key of ['batch_id','round_id','result_state','reason_code','cursor','q','operation','state','created_from','created_to']) {
      if (raw?.[key]) nav[key] = String(raw[key]);
    }
    if (nav.view === 'detail' && !/^\d+$/.test(nav.batch_id || '')) return {tab, view:'list'};
    return nav;
  }
  if (tab === 'teams') {
    const view = raw?.view === 'detail' ? 'detail' : 'list';
    if (view === 'detail') {
      const teamId = typeof raw?.team_id === 'string' ? raw.team_id.trim() : '';
      if (!/^[1-9]\d*$/.test(teamId)) return {tab, view:'list'};
      const section = raw?.section === 'invitations' ? 'invitations' : 'members';
      return {tab, view:'detail', team_id: teamId, section};
    }
    return {tab, view:'list'};
  }
  const module = navigationModuleForTab(tab);
  const view = module === 'outlook' ? 'list' : raw?.view;
  if (module && view && MODULE_VIEW_META[module]?.[view] !== undefined) return {tab, module, view};
  return {tab};
}

function currentNavigationState() {
  const tab = NAV_ALLOWED_TABS.includes(ACTIVE_TAB) ? ACTIVE_TAB : 'overview';
  if (tab === 'bulk' && window.BulkTasks) return normalizeNavigationState(BulkTasks.navigationState());
  if (tab === 'teams' && window.TeamsPage) return normalizeNavigationState(window.TeamsPage.navigationState());
  const module = navigationModuleForTab(tab);
  const view = module ? document.getElementById(`tab-${module}`)?.dataset.moduleView : null;
  return normalizeNavigationState({tab, view});
}

function navigationHash(state) {
  const nav = normalizeNavigationState(state);
  if (nav.tab === 'bulk') {
    const {tab, view, ...params} = nav;
    const query = new URLSearchParams(params).toString();
    return `#bulk/${view}${query ? `?${query}` : ''}`;
  }
  if (nav.tab === 'teams') {
    if (nav.view === 'detail' && nav.team_id) {
      const query = new URLSearchParams({team_id: nav.team_id, section: nav.section || 'members'}).toString();
      return `#teams/detail?${query}`;
    }
    return '#teams';
  }
  return `#${nav.tab}${nav.module && nav.view ? `/${encodeURIComponent(nav.view)}` : ''}`;
}

function parseNavigationHash(hash) {
  const bulk = String(hash || '').match(/^#bulk(?:\/(list|create|detail))?(?:\?(.*))?$/);
  if (bulk) return normalizeNavigationState({...Object.fromEntries(new URLSearchParams(bulk[2] || '')),tab:'bulk',view:bulk[1] || 'list'});
  const teams = String(hash || '').match(/^#teams(?:\/(list|detail))?(?:\?(.*))?$/);
  if (teams) return normalizeNavigationState({...Object.fromEntries(new URLSearchParams(teams[2] || '')),tab:'teams',view:teams[1] || 'list'});
  const parts = String(hash || '').replace(/^#/, '').split('/').filter(Boolean);
  if (!parts.length || !NAV_ALLOWED_TABS.includes(parts[0]) || parts.length > 2) return null;
  let view = '';
  if (parts[1]) {
    try { view = decodeURIComponent(parts[1]); } catch (_) { return null; }
  }
  const nav = normalizeNavigationState({tab: parts[0], view});
  return parts[1] && !nav.view && nav.tab === parts[0] ? null : nav;
}

function historyNavigationState() {
  if (history.state?.[NAV_HISTORY_KEY]) {
    if (history.state.gptConsoleNavTab === 'bulk') return normalizeNavigationState(history.state.gptConsoleBulkNav || {tab:'bulk',view:'list'});
    if (history.state.gptConsoleNavTab === 'teams') return normalizeNavigationState(history.state.gptConsoleTeamsNav || {tab:'teams',view:'list'});
    return normalizeNavigationState({tab: history.state.gptConsoleNavTab, view: history.state.gptConsoleNavView});
  }
  return parseNavigationHash(location.hash);
}

// 窄屏浮层只借用一个同地址历史项。菜单索引和页面参数仍由原页面拥有。
const mobileNavigationViewport = window.matchMedia?.('(max-width: 860px)');
let navigationOverlay = null;
let pendingOverlayReturn = null;

function isNavigationOverlayEntry() {
  return history.state?.[NAV_HISTORY_KEY] && history.state.gptConsoleNavOverlay === location.hash;
}

function beginNavigationOverlay() {
  if (!navigationHistoryBound || !mobileNavigationViewport?.matches || pendingOverlayReturn) return;
  if (!history.state?.[NAV_HISTORY_KEY]) recordNavigationHistory('replace');
  if (!isNavigationOverlayEntry()) {
    history.pushState({...history.state, gptConsoleNavOverlay: location.hash}, '', location.hash);
  }
  navigationOverlay = {hash: location.hash, index: history.state.gptConsoleNavIndex};
  updateNavigationBackButton();
}

function returnFromNavigationOverlay(mode) {
  if (pendingOverlayReturn || !isNavigationOverlayEntry()) return;
  // 刷新或前进到已失效的浮层项时，只回到它对应的页面。孤立项就地清理。
  if (history.length <= 1 || window.navigation?.canGoBack === false) {
    const state = {...history.state, gptConsoleNavIndex: 0};
    delete state.gptConsoleNavOverlay;
    history.replaceState(state, '');
    navigationOverlay = null;
    if (mode) recordNavigationHistory(mode);
    updateNavigationBackButton();
    return;
  }
  navigationOverlay = {hash: location.hash, index: history.state.gptConsoleNavIndex};
  pendingOverlayReturn = {mode};
  updateNavigationBackButton();
  history.back();
}

function cancelNavigationChoice() {
  const choice = $('dialog.choice-sheet[open]');
  if (!choice) return false;
  // 让控件自己的取消处理清理草稿展示、滚动锁和焦点，不能直接移除 open 属性。
  choice.dispatchEvent(new Event('cancel', {cancelable: true}));
  return true;
}

function syncNavigationOverlay() {
  if (mobileNavigationViewport?.matches && (document.body.classList.contains('sidebar-open') || $('dialog.tc-detail-dialog[open], dialog.choice-sheet[open]'))) {
    beginNavigationOverlay();
  } else {
    returnFromNavigationOverlay();
  }
}

function restoreNavigationHistory() {
  const previous = navigationOverlay;
  const pending = pendingOverlayReturn;
  navigationOverlay = pendingOverlayReturn = null;
  if (previous && !isNavigationOverlayEntry() && history.state?.[NAV_HISTORY_KEY] &&
      previous.hash === location.hash && previous.index === history.state.gptConsoleNavIndex) {
    if (pending) {
      // 手动关闭后的回退是异步的，期间的切页或重新打开留给当前意图处理。
      if (pending.mode) recordNavigationHistory(pending.mode);
      syncNavigationOverlay();
    } else if (!cancelNavigationChoice()) {
      closeMobileSidebar();
      if ($('dialog.tc-detail-dialog[open]')) window.TaskCenter?.closeDetail();
    }
    updateNavigationBackButton();
    return;
  }
  if (!isNavigationOverlayEntry() || location.hash !== navigationHash(currentNavigationState())) {
    applyNavigationState(historyNavigationState() || {tab: 'overview'});
  }
  if (isNavigationOverlayEntry()) syncNavigationOverlay();
}

function updateNavigationBackButton() {
  const button = $('#navHistoryBack');
  if (!button) return;
  const index = Number(history.state?.gptConsoleNavIndex || 0);
  button.disabled = Boolean(pendingOverlayReturn) || (index <= 0 && !isNavigationOverlayEntry());
}

function recordNavigationHistory(mode = 'push') {
  if (pendingOverlayReturn) {
    pendingOverlayReturn.mode = mode;
    return;
  }
  const nav = currentNavigationState();
  const hash = navigationHash(nav);
  const current = historyNavigationState();
  const overlay = isNavigationOverlayEntry();
  if ((mode === 'push' || overlay) && current && JSON.stringify(current) === JSON.stringify(nav) && location.hash === hash) {
    updateNavigationBackButton();
    return;
  }
  if (overlay && mode === 'replace' && navigationHistoryBound) {
    returnFromNavigationOverlay(mode);
    return;
  }
  const currentIndex = history.state?.[NAV_HISTORY_KEY] ? Number(history.state.gptConsoleNavIndex || 0) : 0;
  const nextIndex = mode === 'push' ? currentIndex + 1 : currentIndex;
  const nextState = {
    ...(history.state || {}),
    [NAV_HISTORY_KEY]: true,
    gptConsoleNavTab: nav.tab,
    gptConsoleNavView: nav.view || '',
    gptConsoleBulkNav: nav.tab === 'bulk' ? nav : null,
    gptConsoleTeamsNav: nav.tab === 'teams' ? nav : null,
    gptConsoleNavIndex: nextIndex,
  };
  // 侧栏点选其他菜单时，直接把临时项改成新页面，避免在旧页面多停一次。
  delete nextState.gptConsoleNavOverlay;
  navigationOverlay = null;
  history[mode === 'push' && !overlay ? 'pushState' : 'replaceState'](nextState, '', hash);
  updateNavigationBackButton();
}

function applyNavigationState(raw) {
  const nav = normalizeNavigationState(raw);
  if (nav.tab === 'bulk' && window.BulkTasks) BulkTasks.restoreNavigation(nav);
  if (nav.tab === 'teams' && window.TeamsPage) window.TeamsPage.restoreNavigation(nav);
  // 激活标签前先同步目标子视图与归档范围，避免历史恢复或直开 Hash 时先按旧视图发请求。
  if (nav.module && nav.view) {
    const tab = document.getElementById(`tab-${nav.module}`);
    if (tab && tab.dataset.moduleView !== nav.view && nav.tab === ACTIVE_TAB) closePageDialogsForNavigation();
    if (tab) tab.dataset.moduleView = nav.view;
    if (nav.module === 'accounts' && nav.view !== 'sales') {
      SHOW_ARCHIVED_ACCOUNTS = nav.view === 'archived';
      window.AccountsPage?.setAccountView?.(nav.view);
    }
    localStorage.setItem(`gpt_console_module_view_${nav.module}`, nav.view);
    document.querySelectorAll(`[data-module-subnav="${nav.module}"] [data-view]`).forEach(btn => {
      btn.classList.toggle('is-active', btn.dataset.view === nav.view);
    });
  }
  activateTab(nav.tab, true, 'none');
  updateNavigationBackButton();
}

function initializeNavigationHistory(fallbackTab = 'overview') {
  const fromLocation = parseNavigationHash(location.hash);
  if (fromLocation) applyNavigationState(fromLocation);
  else activateTab(fallbackTab, false, 'none');
  recordNavigationHistory('replace');
  if (navigationHistoryBound) return;
  navigationHistoryBound = true;
  $('#navHistoryBack')?.addEventListener('click', () => {
    if (!$('#navHistoryBack').disabled) history.back();
  });
  window.addEventListener('popstate', restoreNavigationHistory);
  mobileNavigationViewport?.addEventListener?.('change', () => {
    if (!mobileNavigationViewport.matches) closeMobileSidebar();
    syncNavigationOverlay();
  });
  // 任务详情和筛选面板都由 Vue 挂载到 body。
  new MutationObserver(records => {
    if (records.some(record => record.target.matches('dialog.tc-detail-dialog, dialog.choice-sheet'))) syncNavigationOverlay();
  }).observe(document.body, {subtree: true, attributes: true, attributeFilter: ['open']});
  syncNavigationOverlay();
}
