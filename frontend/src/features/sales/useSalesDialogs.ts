import { computed, nextTick, ref, type Ref } from 'vue';
import type { SalesApi, SalesEvent, SalesItem, SalesShop } from '../../api/sales';

export function useSalesDialogs(options: {
  api: SalesApi;
  shops: Ref<SalesShop[]>;
  selectedIds: Ref<Set<number>>;
  clearSelection: () => void;
  refreshList: () => Promise<void>;
  releaseItems: (ids: number[]) => Promise<void>;
  loadProducts: (shopId: number | null) => Promise<void>;
  listingProductId: Ref<number | null>;
  addSourceId: Ref<string>;
  notify: (message: string) => void;
  workspace: Ref<HTMLElement | null>;
  dialog: Ref<HTMLElement | null>;
}) {
  const listingOpen = ref(false);
  const managementOpen = ref(false);
  const managementTab = ref<'shops' | 'sources'>('shops');
  const jobsOpen = ref(false);
  const jobs = ref<Awaited<ReturnType<SalesApi['jobs']>>['jobs']>([]);
  const jobsLoading = ref(false);
  const jobsError = ref('');
  const eventsOpen = ref(false);
  const events = ref<SalesEvent[]>([]);
  const eventsItem = ref<SalesItem | null>(null);
  const eventsLoading = ref(false);
  const eventsError = ref('');
  const listingShopId = ref<number | null>(null);
  const listingBusy = ref(false);
  const releaseIds = ref<number[] | null>(null);
  const releaseBusy = ref(false);
  const releaseError = ref('');
  const addOpen = ref(false);
  const addAccountIds = ref('');
  const addBusy = ref(false);
  const deleteBusy = ref(false);
  const restoreFocus = ref<HTMLElement | null>(null);
  let jobsGeneration = 0;
  let eventsGeneration = 0;

  const dialogOpen = computed(
    () =>
      Boolean(releaseIds.value) ||
      listingOpen.value ||
      managementOpen.value ||
      jobsOpen.value ||
      eventsOpen.value ||
      addOpen.value,
  );

  async function focusDialog() {
    await new Promise((resolve) => requestAnimationFrame(resolve));
    options.dialog.value?.querySelector<HTMLElement>('button,input,select')?.focus();
  }

  function closeDialogs() {
    if (deleteBusy.value || releaseBusy.value) return;
    const trigger = restoreFocus.value;
    if (releaseIds.value) {
      releaseIds.value = null;
      releaseError.value = '';
      void nextTick(() => {
        const target = trigger?.isConnected
          ? trigger
          : options.workspace.value?.querySelector<HTMLElement>('[data-sales-refresh]');
        target?.focus({ preventScroll: true });
      });
    } else {
      trigger?.focus({ preventScroll: true });
    }
    listingOpen.value = false;
    managementOpen.value = false;
    jobsOpen.value = false;
    eventsOpen.value = false;
    addOpen.value = false;
    jobsGeneration++;
    eventsGeneration++;
    restoreFocus.value = null;
  }

  function openListing() {
    if (!options.selectedIds.value.size) {
      options.notify('请先选择待售条目。');
      return;
    }
    restoreFocus.value = document.activeElement as HTMLElement;
    listingOpen.value = true;
    listingShopId.value =
      options.shops.value.find((shop) => shop.enabled)?.id || options.shops.value[0]?.id || null;
    if (listingShopId.value != null) void options.loadProducts(listingShopId.value);
    void focusDialog();
  }

  function onListingShopChange(shopId: number | null) {
    listingShopId.value = shopId;
    void options.loadProducts(shopId);
  }

  async function submitListing() {
    if (listingShopId.value == null || options.listingProductId.value == null) {
      options.notify('请选择店铺和商品。');
      return;
    }
    listingBusy.value = true;
    try {
      const result = await options.api.listItems({
        shop_id: listingShopId.value,
        product_id: options.listingProductId.value,
        item_ids: [...options.selectedIds.value],
        request_key: globalThis.crypto?.randomUUID?.() || `sales-${Date.now()}`,
      });
      options.clearSelection();
      listingOpen.value = false;
      options.notify(`上架任务已受理：${result.task_id}`);
      await options.refreshList();
    } catch (cause) {
      options.notify(cause instanceof Error ? cause.message : '上架任务提交失败，请重试。');
    } finally {
      listingBusy.value = false;
    }
  }

  function openRelease(ids: number[], event: MouseEvent) {
    if (!ids.length || dialogOpen.value) return;
    restoreFocus.value = event.currentTarget as HTMLElement;
    releaseIds.value = [...ids];
    releaseError.value = '';
    void focusDialog();
  }

  async function submitRelease() {
    if (!releaseIds.value || releaseBusy.value) return;
    releaseBusy.value = true;
    releaseError.value = '';
    try {
      await options.releaseItems(releaseIds.value);
    } catch (cause) {
      releaseError.value =
        cause instanceof TypeError
          ? '网络请求失败，请重试。'
          : cause instanceof Error
            ? cause.message
            : '移出请求失败，请重试。';
      return;
    } finally {
      releaseBusy.value = false;
    }
    closeDialogs();
  }

  async function submitAdd() {
    const ids = addAccountIds.value
      .split(/[,\s，]+/)
      .map((value) => Number(value))
      .filter((value) => Number.isSafeInteger(value) && value > 0);
    if (!options.addSourceId.value || !ids.length) {
      options.notify('请输入账号 ID，并选择账号来源。');
      return;
    }
    addBusy.value = true;
    try {
      const result = await options.api.addItems({
        source_id: options.addSourceId.value,
        account_ids: [...new Set(ids)],
      });
      addOpen.value = false;
      addAccountIds.value = '';
      options.notify(
        result.failed_count
          ? `已加入 ${result.success_count} 个，失败 ${result.failed_count} 个`
          : `已加入 ${result.success_count} 个`,
      );
      await options.refreshList();
    } catch (cause) {
      options.notify(cause instanceof Error ? cause.message : '加入待售失败，请重试。');
    } finally {
      addBusy.value = false;
    }
  }

  async function openJobs() {
    restoreFocus.value = document.activeElement as HTMLElement;
    jobsOpen.value = true;
    jobs.value = [];
    jobsError.value = '';
    jobsLoading.value = true;
    const current = ++jobsGeneration;
    try {
      const result = await options.api.jobs();
      if (current === jobsGeneration) jobs.value = result.jobs;
    } catch (cause) {
      if (current === jobsGeneration) {
        jobsError.value = cause instanceof Error ? cause.message : '任务回执加载失败，请重试。';
      }
    } finally {
      if (current === jobsGeneration) jobsLoading.value = false;
    }
    void focusDialog();
  }

  async function openEvents(item: SalesItem) {
    restoreFocus.value = document.activeElement as HTMLElement;
    eventsItem.value = item;
    eventsOpen.value = true;
    events.value = [];
    eventsError.value = '';
    eventsLoading.value = true;
    const current = ++eventsGeneration;
    try {
      const result = await options.api.events(item.id);
      if (current === eventsGeneration) events.value = result.events;
    } catch (cause) {
      if (current === eventsGeneration) {
        eventsError.value = cause instanceof Error ? cause.message : '历史记录加载失败，请重试。';
      }
    } finally {
      if (current === eventsGeneration) eventsLoading.value = false;
    }
    void focusDialog();
  }

  function resetDialogGenerations() {
    jobsGeneration++;
    eventsGeneration++;
  }

  function setAddAccountIds(value: string) {
    addAccountIds.value = value;
  }

  function setManagementTab(value: 'shops' | 'sources') {
    managementTab.value = value;
  }

  function setDeleteBusy(value: boolean) {
    deleteBusy.value = value;
  }

  return {
    listingOpen,
    managementOpen,
    managementTab,
    jobsOpen,
    jobs,
    jobsLoading,
    jobsError,
    eventsOpen,
    events,
    eventsItem,
    eventsLoading,
    eventsError,
    listingShopId,
    listingBusy,
    releaseIds,
    releaseBusy,
    releaseError,
    addOpen,
    addAccountIds,
    addBusy,
    deleteBusy,
    dialogOpen,
    focusDialog,
    closeDialogs,
    openListing,
    onListingShopChange,
    submitListing,
    openRelease,
    submitRelease,
    submitAdd,
    openJobs,
    openEvents,
    resetDialogGenerations,
    setAddAccountIds,
    setManagementTab,
    setDeleteBusy,
  };
}
