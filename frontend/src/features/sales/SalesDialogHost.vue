<script setup lang="ts">
import { ref } from 'vue';
import SalesAddDialog from './SalesAddDialog.vue';
import SalesEventsDialog from './SalesEventsDialog.vue';
import SalesJobsDialog from './SalesJobsDialog.vue';
import SalesListingDialog from './SalesListingDialog.vue';
import SalesManagementDialog from './SalesManagementDialog.vue';
import SalesReleaseDialog from './SalesReleaseDialog.vue';
import type { SalesApi } from '../../api/sales';
import type { useSalesDialogs } from './useSalesDialogs';
import type { useSalesMeta } from './useSalesMeta';

defineProps<{
  api: SalesApi;
  executorId: string;
  selectedCount: number;
  listingProductId: number | null;
  addSourceId: string;
  dialogs: ReturnType<typeof useSalesDialogs>;
  meta: ReturnType<typeof useSalesMeta>;
  notify: (message: string) => void;
}>();

const emit = defineEmits<{
  'update:listingProductId': [number | null];
  'update:addSourceId': [string];
  shopDeleted: [number];
  openTask: [taskId: string, runId?: string];
}>();

const root = ref<HTMLElement | null>(null);
defineExpose({ root });
</script>

<template>
  <div
    v-if="dialogs.dialogOpen.value"
    ref="root"
    class="sales-modal-backdrop"
    @click.self="dialogs.closeDialogs"
  >
    <SalesReleaseDialog
      v-if="dialogs.releaseIds.value"
      :count="dialogs.releaseIds.value.length"
      :busy="dialogs.releaseBusy.value"
      :error="dialogs.releaseError.value"
      @cancel="dialogs.closeDialogs"
      @confirm="dialogs.submitRelease"
    />
    <SalesListingDialog
      v-else-if="dialogs.listingOpen.value"
      :selected-count="selectedCount"
      :shops="meta.shops.value"
      :products="meta.products.value"
      :shop-id="dialogs.listingShopId.value"
      :product-id="listingProductId"
      :executor-id="executorId"
      :busy="dialogs.listingBusy.value"
      @update:shop-id="dialogs.onListingShopChange"
      @update:product-id="emit('update:listingProductId', $event)"
      @submit="dialogs.submitListing"
      @close="dialogs.closeDialogs"
    />
    <SalesAddDialog
      v-else-if="dialogs.addOpen.value"
      :sources="meta.sources.value"
      :source-id="addSourceId"
      :account-ids="dialogs.addAccountIds.value"
      :busy="dialogs.addBusy.value"
      @update:source-id="emit('update:addSourceId', $event)"
      @update:account-ids="dialogs.setAddAccountIds"
      @submit="dialogs.submitAdd"
      @close="dialogs.closeDialogs"
    />
    <SalesManagementDialog
      v-else-if="dialogs.managementOpen.value"
      :tab="dialogs.managementTab.value"
      :delete-busy="dialogs.deleteBusy.value"
      :api="api"
      :shops="meta.shops.value"
      :sources="meta.sources.value"
      :executor-id="executorId"
      :notify="notify"
      @update:tab="dialogs.setManagementTab"
      @update:delete-busy="dialogs.setDeleteBusy"
      @meta-changed="meta.loadMeta"
      @shop-deleted="emit('shopDeleted', $event)"
      @close="dialogs.closeDialogs"
    />
    <SalesJobsDialog
      v-else-if="dialogs.jobsOpen.value"
      :jobs="dialogs.jobs.value"
      :loading="dialogs.jobsLoading.value"
      :error="dialogs.jobsError.value"
      @refresh="dialogs.openJobs"
      @close="dialogs.closeDialogs"
      @open-task="(taskId, runId) => emit('openTask', taskId, runId)"
    />
    <SalesEventsDialog
      v-else
      :item="dialogs.eventsItem.value"
      :events="dialogs.events.value"
      :loading="dialogs.eventsLoading.value"
      :error="dialogs.eventsError.value"
      @retry="dialogs.eventsItem.value && dialogs.openEvents(dialogs.eventsItem.value)"
      @close="dialogs.closeDialogs"
    />
  </div>
</template>
