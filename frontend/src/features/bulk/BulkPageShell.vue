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
    <header class="bulk-page-heading">
      <h2 data-bulk-title>
        {{ title }}
        <span v-if="navigation.view === 'detail'" class="bulk-heading-id">#{{ navigation.batch_id }}</span>
      </h2>
      <div v-if="navigation.view !== 'list'" class="bulk-actions">
        <button
          type="button"
          class="jobs-tb-btn"
          data-bulk-action="back-list"
          @click="shell.navigate('list')"
        >
          批次列表
        </button>
        <button type="button" class="jobs-tb-btn" data-bulk-action="refresh" @click="shell.refresh(true)">
          刷新
        </button>
        <button
          type="button"
          class="jobs-tb-btn"
          :class="navigation.view === 'create' ? 'is-current' : 'jobs-tb-btn--primary'"
          :aria-current="navigation.view === 'create' ? 'page' : undefined"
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
        @report-close="shell.closeListReport"
      />
    </div>
  </div>
</template>
<style scoped>
.bulk-page-shell {
  min-width: 0;
}
.bulk-page-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
  padding: 10px 14px;
  border: 1px solid var(--ui-color-border);
  border-radius: var(--ui-radius-lg);
  background: var(--ui-color-surface);
  box-shadow: var(--ui-shadow-sm);
}
.bulk-page-heading h2 {
  font-size: 17px;
  font-weight: 700;
  margin: 0;
}
.bulk-page-heading .jobs-tb-btn {
  min-height: 32px;
  height: 32px;
  padding: 0 12px;
}
.bulk-page-heading .jobs-tb-btn.is-current {
  border-color: var(--ui-color-brand);
  background: var(--ui-color-brand-soft);
  color: var(--ui-color-brand);
  box-shadow: none;
}
@media (max-width: 680px) {
  .bulk-page-heading {
    align-items: flex-start;
    flex-wrap: wrap;
    padding: 10px 12px;
  }
  .bulk-page-heading .bulk-actions {
    flex-wrap: wrap;
  }
}
.bulk-page-shell[data-bulk-view='detail'] {
  row-gap: 10px;
}
.bulk-page-shell[data-bulk-view='detail'] > .bulk-page-heading {
  flex-wrap: wrap;
  margin-bottom: 0;
}
.bulk-page-heading h2 {
  overflow-wrap: anywhere;
}
.bulk-heading-id {
  margin-inline-start: 4px;
  color: var(--ui-color-text-secondary);
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
}
</style>
