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

function updateNavigationBackButton() {
  const button = $('#navHistoryBack');
  if (!button) return;
  const index = Number(history.state?.gptConsoleNavIndex || 0);
  button.disabled = index <= 0;
}

function recordNavigationHistory(mode = 'push') {
  const nav = currentNavigationState();
  const hash = navigationHash(nav);
  const current = historyNavigationState();
  if (mode === 'push' && current && JSON.stringify(current) === JSON.stringify(nav) && location.hash === hash) {
    updateNavigationBackButton();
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
  history[mode === 'push' ? 'pushState' : 'replaceState'](nextState, '', hash);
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
  window.addEventListener('popstate', () => {
    applyNavigationState(historyNavigationState() || {tab: 'overview'});
  });
}
