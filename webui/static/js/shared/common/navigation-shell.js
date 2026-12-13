let releaseSidebarScroll = null;

function lockSidebarScroll() {
  const {body, documentElement: root} = document;
  const x = window.scrollX || 0;
  const y = Math.max(0, window.scrollY || root.scrollTop || 0);
  const restore = [];
  function lock(element, name, value) {
    const {style} = element;
    const before = style.getPropertyValue(name);
    const priority = style.getPropertyPriority(name);
    style.setProperty(name, value);
    const applied = style.getPropertyValue(name);
    restore.push(() => {
      if (style.getPropertyValue(name) === applied) style.setProperty(name, before, priority);
    });
  }
  // 保持页面原来的视觉位置，侧栏的独立滚动区仍可正常滑动。
  lock(root, 'overflow', 'hidden');
  lock(body, 'position', 'fixed');
  lock(body, 'top', -y + 'px');
  lock(body, 'width', '100%');
  lock(body, 'overflow', 'hidden');
  const scrim = $('#sidebarScrim');
  if (scrim) lock(scrim, 'touch-action', 'none');
  return () => {
    restore.forEach(reset => reset());
    window.scrollTo(x, y);
  };
}

function closeMobileSidebar() {
  if (!document.body.classList.contains('sidebar-open')) return;
  document.body.classList.remove('sidebar-open');
  $('#mobileNavToggle')?.setAttribute('aria-expanded', 'false');
  releaseSidebarScroll?.();
  releaseSidebarScroll = null;
  // 菜单切页会在同一调用栈内写入新地址，等它先复用临时历史项。
  queueMicrotask(syncNavigationOverlay);
}

function toggleMobileSidebar() {
  if (document.body.classList.contains('sidebar-open')) return closeMobileSidebar();
  if (!mobileNavigationViewport?.matches || document.body.matches('.modal-open, .em-native-dialog-lock')) return;
  beginNavigationOverlay();
  releaseSidebarScroll = lockSidebarScroll();
  document.body.classList.add('sidebar-open');
  $('#mobileNavToggle')?.setAttribute('aria-expanded', 'true');
}

function containVerticalScroll(el) {
  if (!el || el.dataset.scrollContained === '1') return;
  el.dataset.scrollContained = '1';
  el.addEventListener('wheel', event => {
    const overflowY = getComputedStyle(el).overflowY;
    if (overflowY !== 'auto' && overflowY !== 'scroll') return;
    const canScroll = el.scrollHeight > el.clientHeight + 1;
    const atTop = el.scrollTop <= 0;
    const atBottom = el.scrollTop + el.clientHeight >= el.scrollHeight - 1;
    if (!canScroll || (event.deltaY < 0 && atTop) || (event.deltaY > 0 && atBottom)) {
      event.preventDefault();
    }
  }, { passive: false });
}

function updateTopbarClock() {
  const el = $('#topbarClock');
  if (!el) return;
  el.textContent = new Intl.DateTimeFormat('zh-CN', {
    month:'2-digit', day:'2-digit', hour:'2-digit', minute:'2-digit', hour12:false
  }).format(new Date()).replace('/', ' / ');
}

function closePageDialogsForNavigation() {
  cancelNavigationChoice();
  window.DashboardPage?.closeDialogs?.();
  window.RegistrationPage?.closeDetail?.();
  window.TeamsPage?.closeDialogs?.();
  window.SalesPage?.closeDialogs?.();
  window.EmailPage?.closeDialogs();
  window.ProxyTraffic?.closeDetail({restoreFocus:false});
  window.TaskCenter?.closeDetail();
  // 离开页面时走完整关闭逻辑，清理轮询、焦点状态和滚动锁。
  const dialogs = [
    ['accountDetailDrawer', typeof closeAccountDetail === 'function' ? () => closeAccountDetail(false) : null],
    ['emailChangeModal', typeof closeEmailChangeModal === 'function' ? () => closeEmailChangeModal({restoreFocus:false}) : null],
    ['liveLogPanel', typeof closeLiveLogModal === 'function' ? closeLiveLogModal : null],
    ['overviewCustomizer', typeof closeOverviewCustomizer === 'function' ? closeOverviewCustomizer : null],
  ];
  for (const [id, close] of dialogs) {
    const panel = document.getElementById(id);
    if (panel && !panel.classList.contains('hidden') && close) close();
  }
}

function activateTab(tab, persist=true, historyMode=persist ? 'push' : 'none') {
  if (!NAV_ALLOWED_TABS.includes(tab)) tab = 'overview';
  if (tab !== ACTIVE_TAB) closePageDialogsForNavigation();
  // 切换菜单时清理非键盘聚焦的残留焦点，避免旧菜单项留下背景高亮。
  const focusedSidebarBtn = document?.activeElement?.closest?.('.sidebar-nav button');
  if (focusedSidebarBtn) {
    let keepKeyboardFocus = false;
    try { keepKeyboardFocus = focusedSidebarBtn.matches?.(':focus-visible'); } catch (_) {}
    if (!keepKeyboardFocus) focusedSidebarBtn.blur?.();
  }
  ACTIVE_TAB = tab;
  const sidebarTab = tab;
  $$('.sidebar-nav button[data-tab]').forEach(x => {
    const subnav = x.classList.contains('sidebar-subnav-item');
    const active = x.dataset.tab === (subnav ? tab : sidebarTab);
    x.classList.toggle(subnav ? 'is-active' : 'active', active);
    if (active) x.setAttribute('aria-current', 'page');
    else x.removeAttribute('aria-current');
  });
  $$('.sidebar-module[data-sidebar-module]').forEach(item => {
    item.classList.toggle('is-open', item.dataset.sidebarModule === sidebarTab);
  });
  const contentTabs = ['overview','register','bulk','teams','accounts','codex','outlook','proxy-traffic','config'];
  const accountTab = $('#tab-accounts');
  if (tab === 'tasks' && accountTab) accountTab.dataset.moduleView = 'tasks';
  if (tab === 'accounts' && accountTab?.dataset.moduleView === 'tasks') {
    const savedAccountsView = localStorage.getItem('gpt_console_module_view_accounts');
    accountTab.dataset.moduleView = Object.hasOwn(MODULE_VIEW_META.accounts, savedAccountsView)
      ? savedAccountsView : SHOW_ARCHIVED_ACCOUNTS ? 'archived' : 'active';
  }
  const contentTab = tab === 'tasks' ? 'accounts' : tab;
  contentTabs.forEach(t => $('#tab-'+t).classList.toggle('hidden', t !== contentTab));
  if (typeof updateModalScrollLock === 'function') updateModalScrollLock();
  const meta = TAB_META[tab];
  const currentView = document.getElementById(`tab-${contentTab}`)?.dataset.moduleView;
  const description = MODULE_VIEW_META[tab]?.[currentView] ?? meta.description;
  if ($('#topbarTitle')) $('#topbarTitle').textContent = meta.title;
  if ($('#topbarDescription')) $('#topbarDescription').textContent = description;
  document.title = `${meta.title} · Turb Console`;
  closeMobileSidebar();
  if (persist) localStorage.setItem('gpt_console_active_tab', tab);
  window.DashboardPage?.setVisible(tab === 'overview');
  if (tab === 'register') {
    window.RegistrationPage?.setView('launch');
    if (!window.RegistrationPage) refreshJobs({coalesce: true});
  }
  window.RegistrationPage?.setVisible(tab === 'register');
  if (tab === 'overview' && !window.DashboardPage) ensureViewLoaded('overview', loadDashboard);
  if (tab === 'bulk' && window.BulkTasks) void BulkTasks.activate();
  window.BulkTasks?.setVisible(tab === 'bulk');
  if (tab === 'teams' && window.TeamsPage) void window.TeamsPage.activate();
  window.TeamsPage?.setVisible(tab === 'teams');
  window.TaskCenter?.setVisible(tab === 'tasks');
  if (tab === 'accounts') {
    const view = $('#tab-accounts')?.dataset.moduleView || 'active';
    if (view !== 'sales') {
      if (window.AccountsPage) {
        if (typeof window.AccountsPage.setAccountView === 'function') window.AccountsPage.setAccountView(view);
        else window.AccountsPage.setArchived(view === 'archived');
      }
      else ensureViewLoaded(`accounts:${view}`, loadAccounts);
    }
  }
  const salesVisible = tab === 'accounts' && $('#tab-accounts')?.dataset.moduleView === 'sales';
  $('#salesPanel')?.classList.toggle('hidden', !salesVisible);
  $('#accountsPanelV2')?.classList.toggle('hidden', salesVisible);
  window.SalesPage?.setVisible(salesVisible);
  window.AccountsPage?.setVisible(tab === 'accounts' && !salesVisible);
  if (tab === 'codex') {
    const archived = $('#tab-codex')?.dataset.moduleView === 'archived';
    window.CodexCredentials?.setArchived(archived);
  }
  window.CodexCredentials?.setVisible(tab === 'codex');
  window.EmailPage?.setView('list');
  window.EmailPage?.setVisible(tab === 'outlook');
  window.ProxyTraffic?.setView($('#tab-proxy-traffic')?.dataset.moduleView || 'pool');
  window.ProxyTraffic?.setVisible(tab === 'proxy-traffic');
  window.ConfigPage?.setVisible(tab === 'config');
  if (tab === 'config') ensureViewLoaded('config', loadConfig, 30000);
  if (historyMode === 'push') recordNavigationHistory();
  else updateNavigationBackButton();
}
