import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch, type Ref } from 'vue';
import type BulkList from './BulkList.vue';
import type BulkCreate from './BulkCreate.vue';
import type BulkDetail from './BulkDetail.vue';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import { normalizeBulkNavigation } from './navigation';
import type { BulkNavigation, BulkPageDependencies } from './contracts';

export function useBulkShellNavigation(options: {
  initialNavigation?: BulkNavigation;
  deps: BulkPageDependencies;
  list: Ref<InstanceType<typeof BulkList> | null>;
  create: Ref<InstanceType<typeof BulkCreate> | null>;
  detail: Ref<InstanceType<typeof BulkDetail> | null>;
  pendingRevision: Ref<number>;
}) {
  const { deps, list, create, detail, pendingRevision } = options;
  const navigation = shallowRef(normalizeBulkNavigation(options.initialNavigation));
  const reportNavigation = shallowRef<BulkNavigation | null>(null);
  const detailNavigation = computed(() => reportNavigation.value ?? navigation.value);
  const listNavigation = shallowRef<BulkNavigation>(
    navigation.value.view === 'list' ? { ...navigation.value } : { tab: 'bulk', view: 'list' },
  );
  const active = ref(false),
    hostVisible = ref(false);
  const browserVisible = useVisibilityGate(() => true);
  let mounted = false,
    disposed = false,
    navigationEpoch = 0,
    visibilityEpoch = 0,
    lastVisible = false,
    timer: ReturnType<typeof setTimeout> | undefined,
    refreshing: Promise<void> | null = null,
    refreshKey = '';

  const visible = computed(() => active.value && hostVisible.value && browserVisible.value);
  const delay = computed(() =>
    !visible.value
      ? 0
      : reportNavigation.value && detail.value?.needsRefresh
        ? 2000
        : navigation.value.view === 'list'
          ? 7000
          : navigation.value.view === 'create'
            ? create.value?.needsRefresh
              ? 2000
              : 0
            : detail.value?.needsRefresh
              ? 2000
              : 0,
  );

  function syncVisibility() {
    hostVisible.value = deps.isVisible?.() ?? true;
    if (!visible.value) reportNavigation.value = null;
    if (lastVisible !== visible.value) {
      visibilityEpoch++;
      lastVisible = visible.value;
    }
    list.value?.setVisible(visible.value && navigation.value.view === 'list');
    create.value?.setVisible(visible.value && navigation.value.view === 'create');
    detail.value?.setVisible(
      visible.value && (navigation.value.view === 'detail' || !!reportNavigation.value),
    );
  }

  function schedule() {
    clearTimeout(timer);
    timer = undefined;
    if (disposed || !delay.value) return;
    timer = setTimeout(() => {
      timer = undefined;
      syncVisibility();
      if (visible.value) void refresh(false);
    }, delay.value);
  }

  async function refresh(force = true): Promise<void> {
    await nextTick();
    if (disposed) return;
    syncVisibility();
    if (!visible.value) return;
    const key = JSON.stringify([navigation.value, reportNavigation.value, visibilityEpoch]);
    if (refreshing && refreshKey === key) return refreshing;
    const task = (async () => {
      try {
        if (navigation.value.view === 'list') await list.value?.refresh(!force);
        else if (navigation.value.view === 'create') await create.value?.refresh(force);
        else await detail.value?.refresh(force);
        if (reportNavigation.value) await detail.value?.refresh(force);
      } finally {
        pendingRevision.value++;
      }
    })();
    refreshing = task;
    refreshKey = key;
    try {
      await task;
    } finally {
      if (refreshing === task) {
        refreshing = null;
        refreshKey = '';
      }
      schedule();
    }
  }

  async function activate() {
    active.value = true;
    await refresh(false);
  }

  async function showReport() {
    await nextTick();
    if (visible.value && navigation.value.view === 'detail') await detail.value?.showReport();
  }

  function setVisible(value: boolean) {
    active.value = value;
    syncVisibility();
    schedule();
  }

  function navigationState(): BulkNavigation {
    return { ...navigation.value };
  }

  function restoreNavigation(value: Partial<BulkNavigation>) {
    if (navigation.value.view === 'list') listNavigation.value = { ...navigation.value };
    navigationEpoch++;
    navigation.value = normalizeBulkNavigation(value);
    if (navigation.value.view === 'list') listNavigation.value = { ...navigation.value };
    reportNavigation.value = null;
  }

  function closeListReport() {
    if (!reportNavigation.value) return;
    navigationEpoch++;
    reportNavigation.value = null;
    syncVisibility();
    schedule();
  }

  async function navigate(view: BulkNavigation['view'], extra: Partial<BulkNavigation> = {}, report = false) {
    if (report && view === 'detail') {
      const ticket = ++navigationEpoch;
      reportNavigation.value = normalizeBulkNavigation({ tab: 'bulk', view, ...extra });
      active.value = true;
      await nextTick();
      syncVisibility();
      await detail.value?.refresh(false);
      if (disposed || ticket !== navigationEpoch || !visible.value || !reportNavigation.value) return;
      if (detail.value?.error) {
        const msg = detail.value.error;
        deps.callbacks.notify(/失败|错误/.test(msg) ? msg : `打开报告失败：${msg}`);
        closeListReport();
        return;
      }
      await detail.value?.showReport();
      schedule();
      return;
    }
    const returning = view === 'list' && navigation.value.view !== 'list' && !Object.keys(extra).length;
    const mode = returning && navigation.value.view === 'create' ? 'replace' : 'push';
    restoreNavigation(returning ? listNavigation.value : { tab: 'bulk', view, ...extra });
    active.value = true;
    deps.onNavigation(navigationState(), mode);
    await refresh(false);
  }

  async function updateNavigation(extra: Partial<BulkNavigation>) {
    closeListReport();
    navigationEpoch++;
    navigation.value = normalizeBulkNavigation({ ...navigation.value, ...extra });
    deps.onNavigation(
      navigationState(),
      Object.keys(extra).every((key) => key === 'cursor') ? 'replace' : 'push',
    );
    await nextTick();
    schedule();
  }

  function visibilityChanged() {
    const was = lastVisible;
    syncVisibility();
    if (!was && visible.value) void refresh(false);
    else schedule();
  }

  watch(delay, schedule, { flush: 'post' });
  watch(
    browserVisible,
    () => {
      if (mounted && !disposed) visibilityChanged();
    },
    { flush: 'sync' },
  );
  onMounted(() => {
    mounted = true;
    syncVisibility();
  });
  onBeforeUnmount(() => {
    disposed = true;
    clearTimeout(timer);
  });

  return {
    navigation,
    reportNavigation,
    detailNavigation,
    visible,
    epoch: () => navigationEpoch,
    isDisposed: () => disposed,
    refresh,
    activate,
    showReport,
    setVisible,
    navigationState,
    restoreNavigation,
    navigate,
    closeListReport,
    updateNavigation,
  };
}
