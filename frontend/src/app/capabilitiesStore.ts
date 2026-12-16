import { ref, shallowRef } from 'vue';
import { request } from '../api/client';
import type { CapabilitiesResponse } from '../api/dashboard';
import type { AccountConfigField } from '../features/accounts/accountFilterLabels';
import type { AccountToolbarCapabilities } from '../features/accounts/accountToolbar';

interface UiSettingsResponse {
  account_batch_workers?: number;
  sales_executor_id?: string;
  settings?: {
    account_batch_workers?: number;
    sales_executor_id?: string;
  };
}

export function createCapabilitiesStore() {
  const capabilities = shallowRef<CapabilitiesResponse>({ features: {}, email_sources: {} });
  const configFields = shallowRef<readonly AccountConfigField[]>([]);
  const configDirtyCount = ref(0);
  const accountBatchWorkers = ref(3);
  const salesExecutorId = ref('local');

  const cache = new Map<string, { value: unknown; expiresAt: number }>();
  const inflight = new Map<string, Promise<unknown>>();

  async function requestCached<T>(url: string, ttlMs = 30000): Promise<T> {
    const active = inflight.get(url);
    if (active) return active as Promise<T>;
    if (ttlMs > 0) {
      const hit = cache.get(url);
      if (hit && hit.expiresAt > Date.now()) return hit.value as T;
    }
    const pending = request<T>(url)
      .then((value) => {
        if (ttlMs > 0) cache.set(url, { value, expiresAt: Date.now() + ttlMs });
        return value;
      })
      .finally(() => {
        inflight.delete(url);
      });
    inflight.set(url, pending);
    return pending;
  }

  function invalidateCache(prefix = ''): void {
    for (const key of cache.keys()) {
      if (!prefix || key.startsWith(prefix)) cache.delete(key);
    }
  }

  function applyCapabilities(value: CapabilitiesResponse): void {
    capabilities.value = value;
  }

  async function loadCapabilities(force = false): Promise<CapabilitiesResponse | null> {
    if (force) invalidateCache('/api/capabilities');
    try {
      const result = await requestCached<CapabilitiesResponse>('/api/capabilities', 30000);
      capabilities.value = result;
      return result;
    } catch {
      return null;
    }
  }

  async function loadUiSettings(force = false): Promise<void> {
    if (force) invalidateCache('/api/ui-settings');
    try {
      const settings = await requestCached<UiSettingsResponse>('/api/ui-settings', 30000);
      const workers = settings.account_batch_workers ?? settings.settings?.account_batch_workers;
      accountBatchWorkers.value = Math.max(1, Number(workers) || 3);
      const executor = settings.sales_executor_id ?? settings.settings?.sales_executor_id;
      if (executor) salesExecutorId.value = String(executor);
    } catch {
      // 保留默认运营工作区参数。
    }
  }

  function readConfigCached(): Promise<readonly AccountConfigField[]> {
    return requestCached<readonly AccountConfigField[]>('/api/config', 30000);
  }

  function setConfigFields(fields: readonly AccountConfigField[]): void {
    configFields.value = fields.map((item) => ({ ...item }));
  }

  function setConfigDirtyCount(count: number): void {
    configDirtyCount.value = Math.max(0, Number(count) || 0);
  }

  function getAccountOperationWorkers(): number {
    const configured = configFields.value.find((item) => item.key === 'ACCOUNT_BATCH_WORKERS');
    return Math.max(1, Number(configured?.value ?? accountBatchWorkers.value) || 3);
  }

  function getConfiguredLiveCheckDriver(): string | null {
    const configured = configFields.value.find((item) => item.key === 'ACCOUNT_LIVE_CHECK_DRIVER');
    const value = String(configured?.value ?? '')
      .trim()
      .toLowerCase();
    return value || null;
  }

  function pendingCapabilities(): Promise<CapabilitiesResponse> | undefined {
    return inflight.get('/api/capabilities') as Promise<CapabilitiesResponse> | undefined;
  }

  function featureState(key: string): { enabled?: boolean; reason?: string } | undefined {
    return (capabilities.value.features as AccountToolbarCapabilities | undefined)?.[key];
  }

  return {
    capabilities,
    configFields,
    configDirtyCount,
    salesExecutorId,
    loadCapabilities,
    applyCapabilities,
    loadUiSettings,
    readConfigCached,
    setConfigFields,
    setConfigDirtyCount,
    getAccountOperationWorkers,
    getConfiguredLiveCheckDriver,
    pendingCapabilities,
    invalidateCache,
    featureState,
  };
}

export type CapabilitiesStore = ReturnType<typeof createCapabilitiesStore>;
