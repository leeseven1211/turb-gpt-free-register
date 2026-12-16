import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type {
  CapabilitiesResponse,
  DailyRegistrationQuery,
  DashboardApi,
  DashboardResponse,
  RecentDataDays,
} from '../../api/dashboard';
import { useAbortableRequest } from '../../shared/useAbortableRequest';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import type { DailyRegistrationData, DashboardDeps } from './contracts';

export const DASHBOARD_POLL_MS = 20000;

function readErrorDetails(cause: unknown, fallback: string) {
  if (cause && typeof cause === 'object') {
    const record = cause as { name?: unknown; message?: unknown };
    return {
      name: String(record.name || ''),
      message: typeof record.message === 'string' && record.message ? record.message : fallback,
    };
  }
  return { name: '', message: fallback };
}

export function proxyLabel(platform: unknown) {
  const value = String(platform || '').trim();
  return (
    (
      {
        '1024proxy': '1024Proxy',
        '711proxy': '711Proxy',
        manual: '手动代理池',
        '1024': '1024Proxy',
        pool: '静态代理池',
        none: '直连',
        direct: '直连',
      } as Record<string, string>
    )[value.toLowerCase()] ||
    value ||
    '未配置'
  );
}

export function useDashboard(api: DashboardApi, deps: DashboardDeps = {}) {
  const data = ref<DashboardResponse | null>(null);
  const caps = ref<CapabilitiesResponse>({});
  const daily = ref<DailyRegistrationData | null>(null);
  const dailyLoading = ref(false);
  const dailyError = ref('');
  const dailyUpdatedAt = ref<string | null>(null);
  const dailyRequestedRange = ref<DailyRegistrationQuery>({ recentDataDays: 3 });
  const dailyDisplayedRange = ref<{ from?: string; to?: string; recentDataDays?: RecentDataDays } | null>(
    null,
  );
  const dailyDisplayedQueryKey = ref('');
  const loading = ref(false);
  const error = ref('');
  const updatedAt = ref<number | null>(null);
  const visible = ref(Boolean(deps.visible));
  const activeVisible = useVisibilityGate(() => visible.value);
  const loaded = ref(false);
  const coreRequest = useAbortableRequest();
  const dailyRequest = useAbortableRequest();
  let timer: number | undefined,
    inflight: Promise<void> | undefined,
    dailyInflight: Promise<void> | undefined,
    dailyInflightKey = '',
    corePending = false,
    mounted = false,
    disposed = false;
  let dailyQuery: DailyRegistrationQuery = { recentDataDays: 3 };
  const dailyQueryKey = (query: DailyRegistrationQuery) =>
    query.recentDataDays !== undefined
      ? JSON.stringify(['recent', query.recentDataDays])
      : JSON.stringify(['custom', query.from || '', query.to || '']);

  function loadDaily(query?: DailyRegistrationQuery): Promise<void> {
    if (disposed || !activeVisible.value || !api.registrationDaily) return Promise.resolve();
    const selected: DailyRegistrationQuery = query === undefined ? dailyQuery : { ...query };
    const key = dailyQueryKey(selected);
    if (dailyInflight && dailyInflightKey === key) return dailyInflight;
    dailyQuery = selected;
    dailyRequestedRange.value = selected;
    const req = dailyRequest.start();
    dailyLoading.value = true;
    dailyError.value = '';
    const isCurrent = () => !disposed && req.isCurrent() && activeVisible.value;
    const pending = (async () => {
      try {
        const result = await api.registrationDaily?.(selected, req.signal);
        if (!isCurrent()) return;
        if (!result || result.ok === false) {
          throw new Error(typeof result?.message === 'string' ? result.message : '每日注册统计读取失败');
        }
        daily.value = result as DailyRegistrationData;
        dailyDisplayedRange.value = {
          from: typeof result.date_from === 'string' ? result.date_from : undefined,
          to: typeof result.date_to === 'string' ? result.date_to : undefined,
          ...(selected.recentDataDays !== undefined ? { recentDataDays: selected.recentDataDays } : {}),
        };
        dailyDisplayedQueryKey.value = key;
        dailyUpdatedAt.value =
          typeof result.updated_at === 'string' ? result.updated_at : new Date().toISOString();
      } catch (cause: unknown) {
        const info = readErrorDetails(cause, '每日注册统计读取失败');
        if (!disposed && req.isCurrent() && !info.name.includes('Abort')) {
          dailyError.value = info.message;
        }
      } finally {
        req.finish();
        if (req.isCurrent()) {
          dailyLoading.value = false;
          dailyInflight = undefined;
        }
      }
    })();
    dailyInflight = pending;
    dailyInflightKey = key;
    return pending;
  }

  function clearTimer() {
    if (timer) window.clearInterval(timer);
    timer = undefined;
  }

  function teardownActive() {
    coreRequest.cancel();
    dailyRequest.cancel();
    inflight = undefined;
    dailyInflight = undefined;
    dailyInflightKey = '';
    corePending = false;
    loading.value = false;
    dailyLoading.value = false;
    clearTimer();
  }

  function setVisible(value: boolean) {
    if (disposed || visible.value === Boolean(value)) return;
    visible.value = Boolean(value);
  }

  function schedule() {
    clearTimer();
    timer = window.setInterval(() => void load(true), DASHBOARD_POLL_MS);
  }

  function load(silent = false): Promise<void> {
    if (disposed || !activeVisible.value) return Promise.resolve();
    const quiet = silent && loaded.value;
    if (inflight) {
      if (!quiet && corePending) loading.value = true;
      return inflight;
    }
    void loadDaily();
    const req = coreRequest.start();
    corePending = true;
    if (!quiet) loading.value = true;
    if (!silent) error.value = '';
    const isCurrent = () => !disposed && req.isCurrent() && activeVisible.value;
    const core = (async () => {
      try {
        const result = await api.dashboard(req.signal);
        if (!isCurrent()) return;
        data.value = result;
        loaded.value = true;
        error.value = '';
        updatedAt.value = Date.now();
        deps.onReady?.();
      } catch (e: unknown) {
        const info = readErrorDetails(e, '总览加载失败');
        if (isCurrent() && !info.name.includes('Abort')) {
          error.value = info.message;
        }
      } finally {
        if (req.isCurrent()) {
          corePending = false;
          loading.value = false;
        }
      }
    })();
    const capabilities = (async () => {
      try {
        const result = await api.capabilities(req.signal);
        if (!isCurrent() || result == null) return;
        caps.value = result || {};
        deps.onCapabilities?.(caps.value);
      } catch {
        /* 能力读取失败时保留当前能力快照，不阻塞总览主数据 */
      }
    })();
    // 能力检查完成前保持刷新合并；加载态只跟随核心总览请求。
    const pending = Promise.allSettled([core, capabilities]).then(() => {
      req.finish();
      if (req.isCurrent()) inflight = undefined;
    });
    inflight = pending;
    return pending;
  }

  const stopVisibility = watch(
    activeVisible,
    (isActive) => {
      if (!mounted || disposed) return;
      if (isActive) {
        schedule();
        void load(true);
      } else {
        teardownActive();
      }
    },
    { flush: 'sync' },
  );

  onMounted(() => {
    mounted = true;
    if (activeVisible.value) {
      schedule();
      void load();
    }
  });
  onBeforeUnmount(() => {
    disposed = true;
    stopVisibility();
    visible.value = false;
    teardownActive();
  });
  watch(
    () => deps.visible,
    (value) => setVisible(Boolean(value)),
  );

  const hasData = computed(() => Boolean(data.value));
  const dailyScopeCurrent = computed(() => {
    if (!daily.value || !dailyRequestedRange.value) return true;
    return dailyQueryKey(dailyRequestedRange.value) === dailyDisplayedQueryKey.value;
  });
  return {
    data,
    caps,
    daily,
    dailyLoading,
    dailyError,
    dailyUpdatedAt,
    dailyRequestedRange,
    dailyDisplayedRange,
    dailyScopeCurrent,
    loading,
    error,
    updatedAt,
    visible,
    hasData,
    load,
    loadDaily,
    setVisible,
  };
}
