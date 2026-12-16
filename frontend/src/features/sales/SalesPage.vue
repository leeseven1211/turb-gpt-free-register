<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import ListPagination from '../../components/ListPagination.vue';
import SalesBanners from './SalesBanners.vue';
import SalesDialogHost from './SalesDialogHost.vue';
import SalesFilters from './SalesFilters.vue';
import SalesTable from './SalesTable.vue';
import type { SalesApi, SalesReceipt } from '../../api/sales';
import { useSalesDialogs } from './useSalesDialogs';
import { useSalesList } from './useSalesList';
import { useSalesMeta } from './useSalesMeta';
import './sales.css';

const props = withDefaults(
  defineProps<{
    api: SalesApi;
    initialVisible?: boolean;
    notify?: (message: string) => void;
    executorId?: string;
    openTask?: (taskId: string, runId?: string) => void;
  }>(),
  { initialVisible: true, executorId: 'local' },
);

const notify = props.notify || ((_message: string) => {});
const visible = ref(props.initialVisible);
const batchReceipts = ref<SalesReceipt[]>([]);
const addSourceId = ref('local');
const listingProductId = ref<number | null>(null);
const dialogHost = ref<InstanceType<typeof SalesDialogHost> | null>(null);
const dialog = computed(() => dialogHost.value?.root ?? null);
const workspace = ref<HTMLElement | null>(null);

const list = useSalesList(
  props.api,
  (message) => notify(message),
  (items) => {
    batchReceipts.value = items.filter((item) => item.status === 'failed' || Boolean(item.error_code));
  },
);
const meta = useSalesMeta({
  api: props.api,
  visible,
  shopFilterId: list.shopId,
  addSourceId,
  listingProductId,
  notify,
});
const dialogs = useSalesDialogs({
  api: props.api,
  shops: meta.shops,
  selectedIds: list.selected,
  clearSelection: list.clearSelection,
  refreshList: list.refresh,
  releaseItems: list.releaseItems,
  loadProducts: meta.loadProducts,
  listingProductId,
  addSourceId,
  notify,
  workspace,
  dialog,
});

const selectedCount = computed(() => list.selected.value.size);

async function refreshAll() {
  await Promise.all([meta.loadMeta(), list.refresh()]);
}

function setVisible(value: boolean) {
  visible.value = value;
  list.setVisible(value);
}

async function syncShop() {
  if (list.shopId.value == null) {
    notify('请先选择店铺。');
    return;
  }
  try {
    const result = await props.api.syncShop(
      list.shopId.value,
      globalThis.crypto?.randomUUID?.() || `sync-${Date.now()}`,
    );
    notify(`同步任务已受理：${result.task_id}`);
    await meta.loadMeta();
    await list.refresh();
  } catch (cause) {
    notify(cause instanceof Error ? cause.message : '同步任务提交失败，请重试。');
  }
}

function handleShopDeleted(shopId: number) {
  if (dialogs.listingShopId.value === shopId) {
    dialogs.listingShopId.value = null;
    meta.products.value = [];
    listingProductId.value = null;
  }
  list.clearShopFilter(shopId);
  void refreshAll();
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape' && dialogs.dialogOpen.value) {
    event.preventDefault();
    dialogs.closeDialogs();
  }
}

watch(
  () => list.shopId.value,
  (value) => {
    if (value != null) void meta.loadProducts(value);
  },
);
onMounted(() => {
  document.addEventListener('keydown', onKeydown);
  if (visible.value) {
    list.setVisible(true);
    void meta.loadMeta();
  }
});
watch(visible, (value) => {
  if (value && !meta.metaLoaded.value) void meta.loadMeta();
  if (!value) {
    meta.resetMetaGeneration();
    dialogs.resetDialogGenerations();
  }
});
onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown));
defineExpose({
  setVisible,
  refresh: () => Promise.all([list.refresh(), meta.loadMeta()]),
  addAccounts: (sourceId: string, accountIds: number[]) => {
    addSourceId.value = sourceId;
    dialogs.addAccountIds.value = accountIds.join(',');
    dialogs.addOpen.value = true;
    void dialogs.focusDialog();
  },
  closeDialogs: dialogs.closeDialogs,
});
</script>
<template>
  <section v-show="visible" class="sales-page" aria-label="贩卖区">
    <div ref="workspace" class="ui-list sales-workspace" :inert="Boolean(dialogs.releaseIds.value)">
      <SalesFilters
        :total="list.total.value"
        :status="list.status.value"
        :counts="list.counts.value"
        :query="list.queryDraft.value"
        :source-id="list.sourceId.value"
        :shop-id="list.shopId.value"
        :sources="meta.sources.value"
        :shops="meta.shops.value"
        @status="list.setStatus"
        @update:query="list.setQuery"
        @update:source-id="list.setSource"
        @update:shop-id="list.setShop"
        @search="list.search"
      >
        <template #head-actions>
          <div class="sales-head-actions">
            <button
              type="button"
              class="ui-button ui-button--primary"
              data-open-add
              @click="
                dialogs.addOpen.value = true;
                void dialogs.focusDialog();
              "
            >
              加入待售
            </button>
            <button
              type="button"
              class="ui-button"
              data-open-management
              @click="
                dialogs.managementOpen.value = true;
                dialogs.managementTab.value = 'shops';
                void dialogs.focusDialog();
              "
            >
              店铺与来源
            </button>
            <button type="button" class="ui-button" data-open-jobs @click="dialogs.openJobs">任务回执</button>
          </div>
        </template>
        <template #bulk-actions>
          <div v-if="selectedCount" class="sales-bulk-actions" role="group" aria-label="选中销售条目批量操作">
            <span class="sales-selection" role="status">已选 {{ selectedCount }} 项</span>
            <button type="button" class="ui-button" data-open-listing @click="dialogs.openListing">
              选择商品上架
            </button>
            <button
              type="button"
              class="ui-button"
              data-bulk-status="listed"
              @click="list.changeStatus('listed')"
            >
              标记已上架
            </button>
            <button
              type="button"
              class="ui-button"
              data-bulk-status="sold"
              @click="list.changeStatus('sold')"
            >
              标记已售出
            </button>
            <button
              type="button"
              class="ui-button"
              data-bulk-status="for_sale"
              @click="list.changeStatus('for_sale')"
            >
              撤销售出
            </button>
            <button
              type="button"
              class="ui-button"
              data-bulk-release
              @click="dialogs.openRelease([...list.selected.value], $event)"
            >
              移出贩卖区
            </button>
          </div>
        </template>
        <template #actions>
          <div class="ui-list-toolbar__actions">
            <button
              type="button"
              class="ui-button ui-refresh-button"
              data-sales-refresh
              :disabled="list.loading.value"
              @click="refreshAll"
            >
              {{ list.loading.value ? '刷新中…' : '刷新' }}
            </button>
            <button type="button" class="ui-button" :disabled="list.shopId.value == null" @click="syncShop">
              立即同步
            </button>
          </div>
        </template>
      </SalesFilters>
      <SalesBanners
        :meta-error="meta.metaError.value"
        :meta-loading="meta.metaLoading.value"
        :batch-receipts="batchReceipts"
        :sync-errors="meta.syncErrors.value"
        @retry-meta="meta.loadMeta"
        @dismiss-receipts="batchReceipts = []"
      />
      <SalesTable
        :items="list.items.value"
        :selected="list.selected.value"
        :loading="list.loading.value"
        :error="list.error.value"
        @select="list.toggle"
        @select-page="list.togglePage"
        @history="dialogs.openEvents"
        @release="(id, event) => dialogs.openRelease([id], event)"
        @retry="list.refresh"
      />
      <ListPagination
        :page="list.page.value"
        :size="list.pageSize.value"
        :pages="list.pages.value"
        :total="list.total.value"
        :busy="list.loading.value"
        :page-sizes="[20, 50, 100]"
        label="销售条目分页"
        @update:page="list.setPage"
        @update:size="list.setSize"
      />
    </div>
    <SalesDialogHost
      ref="dialogHost"
      :api="api"
      :executor-id="props.executorId"
      :selected-count="selectedCount"
      :listing-product-id="listingProductId"
      :add-source-id="addSourceId"
      :dialogs="dialogs"
      :meta="meta"
      :notify="notify"
      @update:listing-product-id="listingProductId = $event"
      @update:add-source-id="addSourceId = $event"
      @shop-deleted="handleShopDeleted"
      @open-task="(taskId, runId) => props.openTask?.(taskId, runId)"
    />
  </section>
</template>
