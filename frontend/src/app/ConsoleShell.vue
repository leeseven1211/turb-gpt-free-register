<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue';
import { notifyToast } from '../shared/toast';
import { syncModalScrollLock } from './accountsCoordinator';
import { createAppCoordinator, type AppCoordinator } from './appCoordinator';
import { createCapabilitiesStore } from './capabilitiesStore';
import { createConsoleNavigation, type ConsoleNavigation } from './navigation';
import type { ConsoleTab, ModuleWithViews } from './navigationTypes';
import { domainsForTab, IDLE_PREFETCH_DOMAINS } from './sidebarMenu';
import SidebarNav from './SidebarNav.vue';
import TopBar from './TopBar.vue';
import AccountsPanel from './panels/AccountsPanel.vue';
import BulkPanel from './panels/BulkPanel.vue';
import CodexPanel from './panels/CodexPanel.vue';
import ConfigPanel from './panels/ConfigPanel.vue';
import DashboardPanel from './panels/DashboardPanel.vue';
import EmailPanel from './panels/EmailPanel.vue';
import ProxyPanel from './panels/ProxyPanel.vue';
import RegistrationPanel from './panels/RegistrationPanel.vue';
import SalesPanel from './panels/SalesPanel.vue';
import TaskCenterPanel from './panels/TaskCenterPanel.vue';
import TeamsPanel from './panels/TeamsPanel.vue';

const emit = defineEmits<{ logout: [] }>();

const store = createCapabilitiesStore();
let coordinator!: AppCoordinator;

const nav: ConsoleNavigation = createConsoleNavigation({
  hooks: {
    getBulkState: () => coordinator?.getBulkState() ?? null,
    restoreBulkState: (state) => coordinator?.restoreBulkState(state as unknown as Record<string, unknown>),
    getTeamsState: () => coordinator?.getTeamsState() ?? null,
    restoreTeamsState: (state) => coordinator?.restoreTeamsState(state as unknown as Record<string, unknown>),
    closeDialogs: () => coordinator?.closeDialogs(),
    closeTaskDetail: () => coordinator?.getDomainHandle('tasks')?.closeDetail(),
    syncExternalModalLock: syncModalScrollLock,
    onActivate: () => coordinator?.syncActivation(),
  },
});

coordinator = createAppCoordinator({ nav, store });

const accountsModuleView = computed(() =>
  nav.activeTab.value === 'tasks' ? 'tasks' : nav.moduleViews.accounts,
);
const bulkView = computed(() => coordinator.getBulkState().view || 'list');

function handlePrefetchTab(tab: ConsoleTab): void {
  const modView = tab === 'accounts' ? nav.moduleViews.accounts : undefined;
  for (const domain of domainsForTab(tab, modView)) {
    coordinator.prefetchDomain(domain);
  }
}

function handleFeatureUnavailableClick(event: MouseEvent): void {
  const target = event.target;
  if (!(target instanceof Element)) return;
  const blocked = target.closest('button.feature-unavailable');
  if (!blocked || !(blocked instanceof HTMLElement)) return;
  event.preventDefault();
  event.stopImmediatePropagation();
  const feature = blocked.dataset.feature || '';
  const gate = store.featureState(feature);
  notifyToast(gate?.reason || '功能缺少必要配置');
}

function handleKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape') nav.closeMobileSidebar();
}

function handleVisibilityChange(): void {
  coordinator.onVisibilityChange();
}

let idleHandle: number | null = null;
let usesIdleCallback = false;

onMounted(() => {
  void store.loadUiSettings();
  void store.loadCapabilities().then((caps) => {
    if (caps) coordinator.onCapabilities(caps);
  });
  nav.initialize();
  coordinator.syncActivation();

  document.addEventListener('keydown', handleKeydown);
  document.addEventListener('visibilitychange', handleVisibilityChange);
  document.addEventListener('click', handleFeatureUnavailableClick, true);

  const runPrefetch = () => {
    for (const domain of IDLE_PREFETCH_DOMAINS) {
      coordinator.prefetchDomain(domain);
    }
  };
  if (typeof window.requestIdleCallback === 'function') {
    usesIdleCallback = true;
    idleHandle = window.requestIdleCallback(runPrefetch, { timeout: 2500 });
  } else {
    idleHandle = window.setTimeout(runPrefetch, 1500);
  }
});

onBeforeUnmount(() => {
  document.removeEventListener('keydown', handleKeydown);
  document.removeEventListener('visibilitychange', handleVisibilityChange);
  document.removeEventListener('click', handleFeatureUnavailableClick, true);
  if (idleHandle !== null) {
    if (usesIdleCallback && typeof window.cancelIdleCallback === 'function') {
      window.cancelIdleCallback(idleHandle);
    } else {
      window.clearTimeout(idleHandle);
    }
  }
  nav.destroy();
});
</script>

<template>
  <SidebarNav
    :active-tab="nav.activeTab.value"
    :module-views="nav.moduleViews as Record<ModuleWithViews, string>"
    :bulk-view="bulkView"
    :config-dirty-count="store.configDirtyCount.value"
    @select-tab="nav.activateTab($event)"
    @select-view="(mod, view) => nav.setModuleView(mod, view)"
    @select-bulk-view="(view) => void coordinator.openBulkNavigation(view)"
    @prefetch="handlePrefetchTab"
    @logout="emit('logout')"
  />

  <div id="sidebarScrim" class="sidebar-scrim" aria-hidden="true" @click="nav.closeMobileSidebar()" />
  <TopBar
    :title="nav.pageMeta.value.title"
    :description="nav.pageMeta.value.description"
    :sidebar-open="nav.sidebarOpen.value"
    :can-go-back="nav.canGoBack.value"
    @toggle-sidebar="nav.toggleMobileSidebar()"
    @go-back="nav.goBack()"
  />

  <main>
    <div id="tab-overview" :class="{ hidden: nav.activeTab.value !== 'overview' }">
      <div id="dashboard-page-root">
        <DashboardPanel
          v-if="coordinator.mounted.overview"
          :coordinator="coordinator"
          :store="store"
          @navigate="(tab) => nav.activateTab(tab)"
        />
      </div>
    </div>

    <div
      id="tab-register"
      :class="{ hidden: nav.activeTab.value !== 'register' }"
      :data-module-view="nav.moduleViews.register"
    >
      <div id="registrationRoot">
        <RegistrationPanel v-if="coordinator.mounted.register" :coordinator="coordinator" />
      </div>
    </div>

    <section id="tab-bulk" :class="{ hidden: nav.activeTab.value !== 'bulk' }" aria-label="批量任务">
      <div id="bulk-page-root">
        <BulkPanel v-if="coordinator.mounted.bulk" :coordinator="coordinator" :nav="nav" />
      </div>
    </section>

    <div
      id="tab-accounts"
      :class="{ hidden: nav.activeTab.value !== 'accounts' && nav.activeTab.value !== 'tasks' }"
      :data-module-view="accountsModuleView"
    >
      <h1 class="register-title">账号</h1>
      <section
        id="accountsPanelV2"
        class="accounts-panel-v2"
        :class="{ hidden: nav.activeTab.value !== 'accounts' || nav.moduleViews.accounts === 'sales' }"
        aria-label="账号列表"
      >
        <div id="accountRegistrationReceiptHost"></div>
        <div id="accounts-list-root">
          <AccountsPanel
            v-if="coordinator.mounted.accounts"
            :coordinator="coordinator"
            :store="store"
            :nav="nav"
          />
        </div>
      </section>
      <section
        id="salesPanel"
        :class="{ hidden: nav.activeTab.value !== 'accounts' || nav.moduleViews.accounts !== 'sales' }"
        aria-label="账号贩卖区"
      >
        <div id="sales-root">
          <SalesPanel v-if="coordinator.mounted.sales" :coordinator="coordinator" :store="store" />
        </div>
      </section>
      <div id="accountDetailHost"></div>
      <div id="accountC2aConfirmHost"></div>
      <div id="accountEmailChangeHost"></div>
      <section
        id="accountTasksPanel"
        class="account-tasks-panel"
        :class="{ hidden: nav.activeTab.value !== 'tasks' }"
        aria-label="统一任务中心"
      >
        <div id="task-center-root">
          <TaskCenterPanel v-if="coordinator.mounted.tasks" :coordinator="coordinator" />
        </div>
      </section>
    </div>

    <section id="tab-teams" :class="{ hidden: nav.activeTab.value !== 'teams' }" aria-label="Team 管理">
      <div id="teams-page-root">
        <TeamsPanel v-if="coordinator.mounted.teams" :coordinator="coordinator" :nav="nav" />
      </div>
    </section>

    <div
      id="tab-codex"
      :class="{ hidden: nav.activeTab.value !== 'codex' }"
      :data-module-view="nav.moduleViews.codex"
    >
      <h1 class="register-title">Codex 授权</h1>
      <section id="codex-credentials-root" aria-label="Codex 授权">
        <CodexPanel v-if="coordinator.mounted.codex" :coordinator="coordinator" :store="store" />
      </section>
    </div>

    <div
      id="tab-outlook"
      :class="{ hidden: nav.activeTab.value !== 'outlook' }"
      :data-module-view="nav.moduleViews.outlook"
    >
      <div id="email-page-root">
        <EmailPanel v-if="coordinator.mounted.email" :coordinator="coordinator" />
      </div>
    </div>

    <div
      id="tab-proxy-traffic"
      class="proxy-traffic-page"
      :class="{ hidden: nav.activeTab.value !== 'proxy-traffic' }"
      :data-module-view="nav.moduleViews['proxy-traffic']"
    >
      <div id="proxy-page-root">
        <ProxyPanel v-if="coordinator.mounted.proxy" :coordinator="coordinator" />
      </div>
    </div>

    <div id="tab-config" :class="{ hidden: nav.activeTab.value !== 'config' }">
      <div id="config-page-root">
        <ConfigPanel
          v-if="coordinator.mounted.config"
          :coordinator="coordinator"
          :store="store"
          :initial-active="nav.activeTab.value === 'config'"
        />
      </div>
    </div>
  </main>
</template>
