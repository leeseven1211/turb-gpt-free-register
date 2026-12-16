import { reactive } from 'vue';
import type { AccountListView } from '../features/accounts/queryAdapter';
import { notifyToast, type NotifyFn } from '../shared/toast';
import { createAccountDetailNavigator } from './accountDetailNavigator';
import { createBulkTeamsBridge } from './bulkTeamsBridge';
import type { CapabilitiesStore } from './capabilitiesStore';
import type { DomainHandleMap, DomainKey } from './domainContracts';
import { prefetchDomainModule } from './domainLoaders';
import type { ConsoleNavigation } from './navigation';
import { createTaskConfigBridge } from './taskConfigBridge';

interface Deferred<T> {
  promise: Promise<T>;
  resolve: (value: T) => void;
  reject: (error: unknown) => void;
}

export function createAppCoordinator(options: {
  nav: ConsoleNavigation;
  store: CapabilitiesStore;
  notify?: NotifyFn;
  doc?: Document;
}) {
  const doc = options.doc ?? document;
  const notify: NotifyFn = options.notify ?? ((message, opts) => notifyToast(message, opts));

  const mounted = reactive<Record<DomainKey, boolean>>({
    overview: true,
    register: false,
    accounts: false,
    sales: false,
    tasks: false,
    teams: false,
    bulk: false,
    codex: false,
    email: false,
    proxy: false,
    config: false,
  });

  const handles: Partial<DomainHandleMap> = {};
  const waiters = new Map<DomainKey, Deferred<unknown>>();

  function ensureDomain<K extends DomainKey>(domain: K): Promise<DomainHandleMap[K]> {
    if (handles[domain]) return Promise.resolve(handles[domain]!);
    mounted[domain] = true;
    let waiter = waiters.get(domain);
    if (!waiter) {
      let resolve!: (value: unknown) => void;
      let reject!: (error: unknown) => void;
      const promise = new Promise((done, fail) => {
        resolve = done;
        reject = fail;
      });
      waiter = { promise, resolve, reject };
      waiters.set(domain, waiter);
    }
    return waiter.promise as Promise<DomainHandleMap[K]>;
  }

  function registerHandle<K extends DomainKey>(domain: K, handle: DomainHandleMap[K]): void {
    handles[domain] = handle;
    const waiter = waiters.get(domain);
    if (waiter) {
      waiters.delete(domain);
      waiter.resolve(handle);
    }
    syncDomain(domain);
  }

  function unregisterHandle<K extends DomainKey>(domain: K, handle: DomainHandleMap[K]): void {
    if (handles[domain] === handle) delete handles[domain];
  }

  function failHandle(domain: DomainKey, error: unknown): void {
    const waiter = waiters.get(domain);
    if (waiter) {
      waiters.delete(domain);
      waiter.reject(error);
    }
  }

  const accountNavigator = createAccountDetailNavigator({
    nav: options.nav,
    ensureAccounts: () => ensureDomain('accounts'),
    getAccountsHandle: () => handles.accounts ?? null,
    notify,
  });

  const bulkTeams = createBulkTeamsBridge({
    nav: options.nav,
    doc,
    notify,
    handles,
    ensureDomain,
    invalidateAccountDetail: accountNavigator.invalidate,
  });

  const taskConfig = createTaskConfigBridge({
    nav: options.nav,
    store: options.store,
    notify,
    handles,
    ensureDomain,
  });

  function syncDomain(domain: DomainKey): void {
    const tab = options.nav.activeTab.value;
    const accountsView = options.nav.moduleViews.accounts;
    const salesVisible = tab === 'accounts' && accountsView === 'sales';
    if (!handles[domain]) return;

    if (domain === 'overview') handles.overview?.setVisible(tab === 'overview');
    if (domain === 'register') {
      const visible = tab === 'register';
      handles.register?.setVisible(visible);
      if (visible && taskConfig.consumeRegistrationMetadataDirty()) void handles.register?.ensureMeta(true);
    }
    if (domain === 'accounts') {
      const active = tab === 'accounts' && !salesVisible;
      if (tab === 'accounts' && accountsView !== 'sales')
        handles.accounts?.setAccountView(accountsView as AccountListView);
      const pendingTeam = bulkTeams.consumeTeamCandidate();
      if (pendingTeam) handles.accounts?.enterTeamCandidateMode(pendingTeam);
      handles.accounts?.setVisible(active);
      if (!active) accountNavigator.invalidate();
    }
    if (domain === 'sales') handles.sales?.setVisible(salesVisible);
    if (domain === 'tasks') {
      if (tab !== 'tasks') handles.tasks?.setVisible(false);
      else if (!taskConfig.isOpeningTasks()) handles.tasks?.setVisible(true);
    }
    if (domain === 'teams') {
      const visible = tab === 'teams' && !doc.hidden;
      handles.teams?.navigate(bulkTeams.getTeamsNav(), 'replace', { emit: false });
      handles.teams?.setVisible(visible);
      if (visible) void bulkTeams.drainTeams(handles.teams!);
    }
    if (domain === 'bulk') {
      const visible = tab === 'bulk';
      handles.bulk?.restoreNavigation(bulkTeams.getBulkNav());
      handles.bulk?.setVisible(visible);
      if (visible) void handles.bulk?.activate().then(() => bulkTeams.drainBulk(handles.bulk!));
    }
    if (domain === 'codex') {
      handles.codex?.setArchived(options.nav.moduleViews.codex === 'archived');
      handles.codex?.setVisible(tab === 'codex');
    }
    if (domain === 'email') {
      handles.email?.setView('list');
      handles.email?.setVisible(tab === 'outlook');
    }
    if (domain === 'proxy') {
      handles.proxy?.setView((options.nav.moduleViews['proxy-traffic'] || 'pool') as 'pool' | 'records');
      handles.proxy?.setVisible(tab === 'proxy-traffic');
    }
    if (domain === 'config') {
      const visible = tab === 'config';
      handles.config?.setVisible(visible);
      if (visible) {
        const group = taskConfig.consumePendingConfigGroup();
        if (group) handles.config?.open(group);
        if (taskConfig.isConfigStale()) {
          void handles.config?.refresh().then(() => taskConfig.onConfigReady());
        }
      }
    }
  }

  function syncActivation(): void {
    const tab = options.nav.activeTab.value;
    if (tab === 'overview') mounted.overview = true;
    else if (tab === 'register') mounted.register = true;
    else if (tab === 'bulk') mounted.bulk = true;
    else if (tab === 'teams') mounted.teams = true;
    else if (tab === 'tasks') mounted.tasks = true;
    else if (tab === 'accounts') {
      if (options.nav.moduleViews.accounts === 'sales') mounted.sales = true;
      else mounted.accounts = true;
    } else if (tab === 'codex') mounted.codex = true;
    else if (tab === 'outlook') mounted.email = true;
    else if (tab === 'proxy-traffic') mounted.proxy = true;
    else if (tab === 'config') mounted.config = true;
    (Object.keys(handles) as DomainKey[]).forEach(syncDomain);
  }

  function closeDialogs(): void {
    handles.register?.closeDetail?.();
    handles.teams?.closeDialogs?.();
    handles.sales?.closeDialogs?.();
    handles.email?.closeDialogs?.();
    handles.proxy?.closeDetail?.({ restoreFocus: false });
    taskConfig.invalidateTaskDetail();
    handles.tasks?.closeDetail?.();
    handles.accounts?.closeDetail?.(false);
    handles.accounts?.closeEmailChange?.({ restoreFocus: false });
    handles.accounts?.closeLiveLog?.();
  }

  function onVisibilityChange(): void {
    if (doc.hidden) {
      accountNavigator.invalidate();
      if (options.nav.activeTab.value === 'teams') {
        handles.teams?.setVisible(false);
        handles.teams?.closeDialogs({ preserveCandidate: true });
      }
      return;
    }
    if (options.nav.activeTab.value === 'teams' && handles.teams) {
      handles.teams.setVisible(true);
      void bulkTeams.drainTeams(handles.teams);
    }
  }

  return {
    mounted,
    ensureDomain,
    registerHandle,
    unregisterHandle,
    failHandle,
    syncActivation,
    closeDialogs,
    onVisibilityChange,
    getBulkState: bulkTeams.getBulkState,
    restoreBulkState: bulkTeams.restoreBulkState,
    getTeamsState: bulkTeams.getTeamsState,
    restoreTeamsState: bulkTeams.restoreTeamsState,
    openTasks: taskConfig.openTasks,
    openTaskDetail: taskConfig.openTaskDetail,
    openAccountDetail: (id: string | number) => accountNavigator.openDetailById(id),
    enterTeamCandidateMode: bulkTeams.enterTeamCandidateMode,
    openJoinFromAccounts: bulkTeams.openJoinFromAccounts,
    openBulkFromAccounts: bulkTeams.openBulkFromAccounts,
    openBulkNavigation: bulkTeams.openBulkNavigation,
    navigateTeams: bulkTeams.navigateTeams,
    openSales: taskConfig.openSales,
    openConfigGroup: taskConfig.openConfigGroup,
    onCapabilities: taskConfig.onCapabilities,
    onConfigSaved: taskConfig.onConfigSaved,
    onConfigReady: taskConfig.onConfigReady,
    onEmailInventoryChanged: taskConfig.onEmailInventoryChanged,
    reloadCodex: () => handles.codex?.refresh(),
    refreshAccountsIfActive: () => {
      if (options.nav.activeTab.value === 'accounts') void handles.accounts?.refresh();
    },
    openRegistrationLog: (id: string | number) => {
      void ensureDomain('register').then((api) => api.openLog(id));
    },
    refreshSummary: () => handles.register?.loadSummary(),
    getDomainHandle: <K extends DomainKey>(domain: K) => handles[domain],
    prefetchDomain: (domain: DomainKey) => {
      prefetchDomainModule(domain);
    },
  };
}

export type AppCoordinator = ReturnType<typeof createAppCoordinator>;
