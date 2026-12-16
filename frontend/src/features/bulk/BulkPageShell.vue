<script setup lang="ts">
import { computed, ref } from 'vue';
import BulkList from './BulkList.vue';
import BulkCreate from './BulkCreate.vue';
import BulkDetail from './BulkDetail.vue';
import BulkReceiptRecovery from './BulkReceiptRecovery.vue';
import './bulk-shell.css';
import type {
  BulkIntentClient,
  BulkIntentRecord,
  BulkNavigation,
  BulkPageDependencies,
  BulkRecord,
  BulkSliceCallbacks,
} from './contracts';
import { useBulkShellNavigation } from './useBulkShellNavigation';
import { useBulkShellRecovery } from './useBulkShellRecovery';

const props = defineProps<{ deps: BulkPageDependencies; initialNavigation?: BulkNavigation }>();
const pendingRevision = ref(0);
const list = ref<InstanceType<typeof BulkList> | null>(null),
  create = ref<InstanceType<typeof BulkCreate> | null>(null),
  detail = ref<InstanceType<typeof BulkDetail> | null>(null);

const shell = useBulkShellNavigation({
  initialNavigation: props.initialNavigation,
  deps: props.deps,
  list,
  create,
  detail,
  pendingRevision,
});
const { navigation, reportNavigation, detailNavigation, visible } = shell;

function notify(message: string) {
  pendingRevision.value++;
  props.deps.callbacks.notify(message);
}

const recovery = useBulkShellRecovery({
  deps: props.deps,
  visible,
  create,
  pendingRevision,
  epoch: shell.epoch,
  isDisposed: shell.isDisposed,
  navigate: shell.navigate,
  notify,
});
const { seed, recovering, pending } = recovery;

const callbacks: BulkSliceCallbacks = {
  ...props.deps.callbacks,
  navigate: (view, extra, focus) => {
    void shell.navigate(view, extra, focus);
  },
  updateNavigation: (extra) => {
    void shell.updateNavigation(extra);
  },
  notify,
  copyBatch: (query, source, operationKey) => {
    void recovery.openDraft(query, source, operationKey);
  },
};
const intents: BulkIntentClient = {
  pending: () => {
    void pendingRevision.value;
    return props.deps.intents.pending();
  },
  submit: async <T = BulkRecord,>(scope: string, path: string, body: BulkRecord) => {
    try {
      return await props.deps.intents.submit<T>(scope, path, body);
    } finally {
      pendingRevision.value++;
    }
  },
  recover: async <T = BulkRecord,>(record: BulkIntentRecord) => {
    try {
      return await props.deps.intents.recover<T>(record);
    } finally {
      pendingRevision.value++;
    }
  },
};
const listDeps = { api: props.deps.api, callbacks };
const createDeps = { ...props.deps, intents, callbacks };
const detailDeps = { api: props.deps.api, intents, callbacks, now: props.deps.now };

const title = computed(() =>
  navigation.value.view === 'detail'
    ? detail.value?.batchName || '批次详情'
    : navigation.value.view === 'create'
      ? '新建批次'
      : '批量任务',
);

function openDetailFromReport(batchId: string) {
  shell.closeListReport();
  void shell.navigate('detail', { batch_id: batchId });
}

defineExpose({
  activate: shell.activate,
  setVisible: shell.setVisible,
  refresh: shell.refresh,
  showReport: shell.showReport,
  navigationState: shell.navigationState,
  restoreNavigation: shell.restoreNavigation,
  navigate: shell.navigate,
  fromAccounts: recovery.fromAccounts,
  recover: recovery.recover,
  restoreSelectionRequest: recovery.restoreSelectionRequest,
});
</script>
<template>
  <div class="bulk-page bulk-page-shell" data-bulk-vue :data-bulk-view="navigation.view">
    <header v-if="navigation.view !== 'list'" class="bulk-context-bar">
      <div class="bulk-context-main">
        <button type="button" class="ui-button" data-bulk-action="back-list" @click="shell.navigate('list')">
          ← 批次列表
        </button>
        <h2 class="bulk-context-title" data-bulk-title>
          {{ title }}
          <span v-if="navigation.view === 'detail'" class="bulk-heading-id">#{{ navigation.batch_id }}</span>
        </h2>
      </div>
      <div class="bulk-actions">
        <button
          type="button"
          class="ui-button ui-refresh-button"
          data-bulk-action="refresh"
          @click="shell.refresh(true)"
        >
          刷新
        </button>
        <button
          v-if="navigation.view === 'detail'"
          type="button"
          class="ui-button ui-button--primary"
          data-bulk-action="new"
          @click="recovery.newBatch"
        >
          新建批次
        </button>
      </div>
    </header>
    <BulkReceiptRecovery
      v-if="navigation.view !== 'create'"
      :pending="pending"
      :disabled="recovering"
      :recovering="recovering"
      @recover="recovery.recover"
    />
    <div data-bulk-content>
      <BulkList v-show="navigation.view === 'list'" ref="list" :navigation="navigation" :deps="listDeps" />
      <BulkCreate
        v-show="navigation.view === 'create'"
        ref="create"
        :navigation="navigation"
        :deps="createDeps"
        :seed="seed"
        :visible="visible && navigation.view === 'create'"
      />
      <BulkDetail
        v-show="navigation.view === 'detail'"
        ref="detail"
        :navigation="detailNavigation"
        :deps="detailDeps"
        :visible="visible && (navigation.view === 'detail' || !!reportNavigation)"
        :report-overlay="!!reportNavigation"
        @report-close="shell.closeListReport"
        @open-detail="openDetailFromReport"
      />
    </div>
  </div>
</template>
