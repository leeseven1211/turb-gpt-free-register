function _injectPreloadLink(url, rel, asType = '') {
  if (!url || _PREFETCHED_ASSET_URLS.has(url) || !document.head) return;
  _PREFETCHED_ASSET_URLS.add(url);
  const link = document.createElement('link');
  link.rel = rel;
  if (asType) link.as = asType;
  link.href = url;
  document.head.appendChild(link);
}

function prefetchTabAssets(tabName) {
  if (!tabName) return;
  const contentTab = tabName === 'tasks' ? 'accounts' : tabName;
  const panel = document.getElementById(`tab-${contentTab}`);
  if (!panel) return;
  const selector = tabName === 'tasks'
    ? '[data-module-url*="task-center"], [data-style-url]'
    : tabName === 'accounts'
      ? '[data-module-url*="accounts"], [data-style-url]'
      : '[data-module-url], [data-style-url]';
  panel.querySelectorAll(selector).forEach((node) => {
    const moduleUrl = node.dataset?.moduleUrl;
    const styleUrl = node.dataset?.styleUrl;
    if (moduleUrl) _injectPreloadLink(moduleUrl, 'modulepreload');
    if (styleUrl) _injectPreloadLink(styleUrl, 'preload', 'style');
  });
}

function _scheduleIdleModulePrefetch() {
  const queue = ['register', 'accounts', 'tasks', 'outlook', 'codex'];
  const run = () => queue.forEach((tab) => prefetchTabAssets(tab));
  if (typeof window.requestIdleCallback === 'function') {
    window.requestIdleCallback(run, { timeout: 2500 });
  } else {
    window.setTimeout(run, 1500);
  }
}

function setModuleView(module, view, persist=true, historyMode='push') {
  const tab = document.getElementById(`tab-${module}`);
  if (!tab || MODULE_VIEW_META[module]?.[view] === undefined) return;
  if (tab.dataset.moduleView !== view) closePageDialogsForNavigation();
  tab.dataset.moduleView = view;
  if (typeof updateModalScrollLock === 'function') updateModalScrollLock();
  if (persist) localStorage.setItem(`gpt_console_module_view_${module}`, view);
  document.querySelectorAll(`[data-module-subnav="${module}"] [data-view]`).forEach(btn => {
    btn.classList.toggle('is-active', btn.dataset.view === view);
  });
  if ($('#topbarDescription')) $('#topbarDescription').textContent = MODULE_VIEW_META[module][view];
  if (module === 'accounts' && view === 'tasks') ensureViewLoaded('account-tasks', loadAccountTasks);
  else if (module === 'accounts' && view !== 'sales') {
    SHOW_ARCHIVED_ACCOUNTS = view === 'archived';
    if (typeof window.AccountsPage?.setAccountView === 'function') window.AccountsPage.setAccountView(view);
    else if (typeof applyAccountsArchivedFilter === 'function') applyAccountsArchivedFilter(view === 'archived');
  }
  if (module === 'accounts') {
    const salesVisible = ACTIVE_TAB === 'accounts' && view === 'sales';
    $('#salesPanel')?.classList.toggle('hidden', !salesVisible);
    $('#accountsPanelV2')?.classList.toggle('hidden', view === 'sales');
    window.SalesPage?.setVisible(salesVisible);
    window.AccountsPage?.setVisible(ACTIVE_TAB === 'accounts' && view !== 'tasks' && view !== 'sales');
  }
  if (module === 'register') {
    window.RegistrationPage?.setView('launch');
    if (!window.RegistrationPage) refreshJobs({coalesce: true});
  }
  if (module === 'codex') {
    window.CodexCredentials?.setArchived(view === 'archived');
    window.CodexCredentials?.setVisible(ACTIVE_TAB === 'codex');
  }
  if (module === 'outlook') {
    window.EmailPage?.setView(view);
    window.EmailPage?.setVisible(ACTIVE_TAB === 'outlook');
  }
  if (module === 'proxy-traffic') {
    window.ProxyTraffic?.setView(view);
    window.ProxyTraffic?.setVisible(ACTIVE_TAB === 'proxy-traffic');
  }
  closeMobileSidebar();
  if (historyMode === 'push') recordNavigationHistory();
  else updateNavigationBackButton();
}

function restoreModuleViewState() {
  Object.entries(MODULE_VIEW_META).forEach(([module, views]) => {
    let saved = localStorage.getItem(`gpt_console_module_view_${module}`);
    if (module === 'register' && saved === 'tasks') {
      saved = 'launch';localStorage.setItem('gpt_console_module_view_register', saved);
    }
    if (module === 'outlook' && saved && saved !== 'list') {
      saved = 'list';localStorage.setItem('gpt_console_module_view_outlook', saved);
    }
    if (!saved || !views[saved]) return;
    const tab = document.getElementById(`tab-${module}`);
    if (!tab) return;
    tab.dataset.moduleView = saved;
    document.querySelectorAll(`[data-module-subnav="${module}"] [data-view]`).forEach(btn => {
      btn.classList.toggle('is-active', btn.dataset.view === saved);
    });
    if (module === 'accounts' && saved !== 'sales') {
      SHOW_ARCHIVED_ACCOUNTS = saved === 'archived';
      window.AccountsPage?.setAccountView?.(saved);
    }
    if (module === 'codex') window.CodexCredentials?.setArchived(saved === 'archived');
  });
}
