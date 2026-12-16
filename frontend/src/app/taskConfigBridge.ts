import type { CapabilitiesResponse } from '../api/dashboard';
import type { TaskFilters, TaskId } from '../api/tasks';
import type { AccountToolbarCapabilities } from '../features/accounts/accountToolbar';
import type { NotifyFn } from '../shared/toast';
import type { CapabilitiesStore } from './capabilitiesStore';
import type { DomainHandleMap, DomainKey } from './domainContracts';
import type { ConsoleNavigation } from './navigation';
import type { ModuleWithViews } from './navigationTypes';

function parseOperationId(value: unknown, optional = false): TaskId {
  if (optional && (value == null || value === '' || value === 0 || value === '0')) return '';
  if (typeof value === 'number') {
    if (Number.isSafeInteger(value) && value > 0) return value;
    throw new Error('任务或运行标识无效');
  }
  if (typeof value !== 'string' || !/^[1-9]\d*$/.test(value)) throw new Error('任务或运行标识无效');
  const numeric = Number(value);
  return Number.isSafeInteger(numeric) ? numeric : value;
}

export function createTaskConfigBridge(options: {
  nav: ConsoleNavigation;
  store: CapabilitiesStore;
  notify: NotifyFn;
  handles: Partial<DomainHandleMap>;
  ensureDomain: <K extends DomainKey>(domain: K) => Promise<DomainHandleMap[K]>;
}) {
  let taskOpenGeneration = 0;
  let openingTasks = false;
  let registrationMetadataDirty = false;
  let configReadyAt = 0;
  let pendingConfigGroup: string | null = null;

  async function openTasks(
    opts: {
      filters?: Partial<TaskFilters>;
      taskId?: TaskId;
      runId?: TaskId | null;
      stepId?: string | null;
    } = {},
  ): Promise<void> {
    const gen = ++taskOpenGeneration;
    try {
      const payload = {
        ...opts,
        ...(opts.taskId != null ? { taskId: parseOperationId(opts.taskId) } : {}),
        ...(opts.runId != null ? { runId: parseOperationId(opts.runId, true) } : {}),
      };
      const api = await options.ensureDomain('tasks');
      if (gen !== taskOpenGeneration) return;
      openingTasks = true;
      try {
        options.nav.activateTab('tasks');
      } finally {
        openingTasks = false;
      }
      await api.open(payload);
      if (options.nav.activeTab.value === 'tasks') api.setVisible(true);
    } catch (error) {
      options.notify(`任务中心加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  async function openTaskDetail(
    taskId: TaskId,
    runId: TaskId | null = null,
    stepId: string | null = null,
  ): Promise<void> {
    const gen = ++taskOpenGeneration;
    try {
      const api = await options.ensureDomain('tasks');
      if (gen === taskOpenGeneration) {
        await api.open({
          taskId: parseOperationId(taskId),
          runId: parseOperationId(runId, true),
          stepId,
        });
      }
    } catch (error) {
      options.notify(`任务中心加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  async function openConfigGroup(group: string): Promise<void> {
    pendingConfigGroup = String(group || '');
    options.nav.activateTab('config');
    try {
      const api = await options.ensureDomain('config');
      if (pendingConfigGroup) {
        api.open(pendingConfigGroup);
        pendingConfigGroup = null;
      }
    } catch (error) {
      options.notify(`配置加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  async function openSales(): Promise<void> {
    options.nav.setModuleView('accounts' as ModuleWithViews, 'sales');
    try {
      const api = await options.ensureDomain('sales');
      await api.refresh();
    } catch {
      // 错误由面板组件处理。
    }
  }

  async function onEmailInventoryChanged(): Promise<void> {
    for (const prefix of [
      '/api/email-sources',
      '/api/capabilities',
      '/api/summary',
      '/api/dashboard',
      '/api/outlook',
    ]) {
      options.store.invalidateCache(prefix);
    }
    const jobs: Array<Promise<unknown>> = [options.store.loadCapabilities(true)];
    if (options.handles.register) {
      jobs.push(options.handles.register.ensureMeta(true), options.handles.register.loadSummary());
    } else {
      registrationMetadataDirty = true;
    }
    const settled = await Promise.allSettled(jobs);
    const rejected = settled.find((item) => item.status === 'rejected') as PromiseRejectedResult | undefined;
    if (rejected) throw rejected.reason;
  }

  function onCapabilities(value: CapabilitiesResponse): void {
    options.store.applyCapabilities(value);
    options.handles.accounts?.setCapabilities((value.features || {}) as AccountToolbarCapabilities);
  }

  function onConfigSaved(): void {
    options.store.invalidateCache('/api/config');
    options.store.invalidateCache('/api/ui-settings');
    configReadyAt = Date.now();
    void options.store.loadCapabilities(true);
    if (options.handles.register) void options.handles.register.ensureMeta(true);
    else registrationMetadataDirty = true;
  }

  return {
    openTasks,
    openTaskDetail,
    openConfigGroup,
    openSales,
    onEmailInventoryChanged,
    onCapabilities,
    onConfigSaved,
    onConfigReady: () => {
      configReadyAt = Date.now();
    },
    isOpeningTasks: () => openingTasks,
    consumeRegistrationMetadataDirty: () => {
      const dirty = registrationMetadataDirty;
      registrationMetadataDirty = false;
      return dirty;
    },
    consumePendingConfigGroup: () => {
      const group = pendingConfigGroup;
      pendingConfigGroup = null;
      return group;
    },
    isConfigStale: () => Date.now() - configReadyAt > 30000,
    invalidateTaskDetail: () => {
      taskOpenGeneration += 1;
    },
  };
}
