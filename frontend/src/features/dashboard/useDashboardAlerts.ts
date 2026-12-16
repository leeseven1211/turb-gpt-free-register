import { computed, ref, watch, type ComputedRef } from 'vue';
import type { DashboardAlert } from './dashboardViewModel';

export const DASHBOARD_DISMISSED_ALERTS_KEY = 'turb.dashboard.dismissedAlerts.v1';

function readDismissedAlerts(): Set<string> {
  try {
    const raw = window.localStorage.getItem(DASHBOARD_DISMISSED_ALERTS_KEY);
    if (!raw) return new Set();
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return new Set();
    return new Set(parsed.filter((item): item is string => typeof item === 'string' && item.length > 0));
  } catch {
    return new Set();
  }
}

function writeDismissedAlerts(ids: Set<string>): void {
  try {
    if (ids.size === 0) {
      window.localStorage.removeItem(DASHBOARD_DISMISSED_ALERTS_KEY);
      return;
    }
    window.localStorage.setItem(DASHBOARD_DISMISSED_ALERTS_KEY, JSON.stringify([...ids]));
  } catch {
    // 浏览器禁用或写满存储时仅保留当前会话内存态。
  }
}

/** 管理总览告警的本地忽略与问题恢复后自动重置。 */
export function useDashboardAlerts(alerts: ComputedRef<DashboardAlert[]>, hasData: ComputedRef<boolean>) {
  const dismissedIds = ref<Set<string>>(readDismissedAlerts());

  function dismiss(id: string): void {
    if (!id || dismissedIds.value.has(id)) return;
    const next = new Set(dismissedIds.value);
    next.add(id);
    dismissedIds.value = next;
    writeDismissedAlerts(next);
  }

  watch(
    [alerts, hasData],
    ([currentAlerts, ready]) => {
      if (!ready || dismissedIds.value.size === 0) return;
      const activeIds = new Set(currentAlerts.map((item) => item.id));
      let changed = false;
      const next = new Set<string>();
      for (const id of dismissedIds.value) {
        if (activeIds.has(id)) next.add(id);
        else changed = true;
      }
      if (!changed) return;
      dismissedIds.value = next;
      writeDismissedAlerts(next);
    },
    { immediate: true },
  );

  const visibleAlerts = computed(() => alerts.value.filter((item) => !dismissedIds.value.has(item.id)));

  return { visibleAlerts, dismiss, dismissedIds };
}
