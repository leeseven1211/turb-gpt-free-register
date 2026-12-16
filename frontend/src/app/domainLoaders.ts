import type { Component } from 'vue';
import type { DomainKey } from './domainContracts';

type ComponentLoader = () => Promise<{ default: Component }>;

export const domainLoaders: Readonly<Record<DomainKey, ComponentLoader>> = {
  overview: () => import('../features/dashboard/DashboardPage.vue'),
  register: () => import('../features/registration/RegistrationPage.vue'),
  accounts: () => import('../features/accounts/AccountsPageShell.vue'),
  sales: () => import('../features/sales/SalesPage.vue'),
  tasks: () => import('../features/tasks/TaskCenter.vue'),
  teams: () => import('../features/teams/TeamsPageShell.vue'),
  bulk: () => import('../features/bulk/BulkPageShell.vue'),
  codex: () => import('../features/codex/CodexCredentials.vue'),
  email: () => import('../features/email/EmailPageShell.vue'),
  proxy: () => import('../features/proxy/ProxyTrafficPage.vue'),
  config: () => import('../features/config/ConfigPage.vue'),
};

const prefetchedDomains = new Set<DomainKey>();

export function prefetchDomainModule(domain: DomainKey): void {
  if (prefetchedDomains.has(domain)) return;
  prefetchedDomains.add(domain);
  void domainLoaders[domain]().catch(() => {
    prefetchedDomains.delete(domain);
  });
}
