<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef } from 'vue';
import type { AccountsReadApi } from '../../api/accounts';
import type { AccountDetailReadApi } from '../../api/accountDetail';
import type { AccountListView, AccountQueryAdapter, AccountQuerySpec } from './queryAdapter';
import type { AccountPresentation, AccountsCallbacks, AccountsLegacyState } from './presentation';
import { accountFacetLabel } from './accountFilterLabels';
import { buildAccountDetailSections } from './accountDetailModel';
import AccountsToolbar from './AccountsToolbar.vue';
import { accountToolbarButtons, type AccountToolbarCapabilities } from './accountToolbar';
import type { AccountActionContext } from './useAccounts';
import type { AccountDetailPresentation } from './useAccountDetail';
import type { AccountActionDispatcher } from './actions';
import AccountsList from './AccountsList.vue';
import AccountDetail from './AccountDetail.vue';
import AccountLiveLogDialog from './AccountLiveLogDialog.vue';
import EmailChange from './EmailChange.vue';
import C2aReimport from './C2aReimport.vue';
import RegistrationRetryReceipt from './RegistrationRetryReceipt.vue';
import AccountOperationReceipts from './AccountOperationReceipts.vue';
import AccountManualImport from './AccountManualImport.vue';
import AccountTeamTargetBanner from './AccountTeamTargetBanner.vue';
import { useAccountManualImport } from './useAccountManualImport';
import { useAccountTeamCandidate, type AccountTeamBridge } from './useAccountTeamCandidate';
import { createAccountShellDispatch } from './useAccountShellDispatch';
import './accountReceipts.css';
import type { RegistrationRetryEntry, RegistrationRetryReceipt as RegistrationReceipt } from './setupActions';
import type { C2aReimportDependencies } from './useC2aReimport';
import type { AccountEmailChangeDependencies } from './useAccountEmailChange';

const props = defineProps<{
  adapter: AccountQueryAdapter;
  api: AccountsReadApi;
  presentation: AccountPresentation;
  callbacks: AccountsCallbacks;
  detailApi: AccountDetailReadApi;
  detailPresentation?: AccountDetailPresentation;
  syncModalScrollLock: () => void;
  actions: AccountActionDispatcher;
  emailChangeDependencies: AccountEmailChangeDependencies;
  c2aDependencies: C2aReimportDependencies;
  initialCapabilities: AccountToolbarCapabilities;
  teamBridge?: AccountTeamBridge;
  request?: (path: string, options?: RequestInit) => Promise<unknown>;
  onOpenSales?: () => void | Promise<unknown>;
  onOpenBulkFromAccounts?: (
    selected: boolean,
    payload: { ids: readonly string[]; query: AccountQuerySpec },
  ) => void | Promise<unknown>;
  onOpenTaskHistory?: (email: string) => void | Promise<unknown>;
}>();

const list = ref<InstanceType<typeof AccountsList>>(),
  drawer = ref<InstanceType<typeof AccountDetail>>(),
  liveLog = ref<InstanceType<typeof AccountLiveLogDialog>>();
const emailChange = ref<InstanceType<typeof EmailChange>>();
const c2a = ref<InstanceType<typeof C2aReimport>>();
const registrationReceipt = ref<InstanceType<typeof RegistrationRetryReceipt>>();
const toolbarSnapshot = shallowRef<AccountsLegacyState>(),
  capabilities = shallowRef(props.initialCapabilities),
  pendingVersion = ref(0);
const busyLabels = shallowRef<Readonly<Record<string, string>>>({});
const resolvedDetailPresentation = computed<AccountDetailPresentation>(
  () =>
    props.detailPresentation ?? {
      buildSections: buildAccountDetailSections,
      sourceLabel: (value) => accountFacetLabel('source', value),
    },
);

let accountsVisible = false;
function owner() {
  if (!list.value) throw new Error('账号列表正在加载，请稍后重试');
  return list.value;
}

const manualImport = useAccountManualImport(
  {
    importAccounts: async (text) => {
      if (!props.api.importAccounts) throw new Error('账号导入接口尚未就绪，请刷新页面后重试');
      return props.api.importAccounts(text);
    },
  },
  {
    refresh: () => owner().refreshForImport(),
    notify: (message, options) => props.callbacks.notify?.(message, options),
  },
);

const teamCandidate = useAccountTeamCandidate({
  getActionContext: () => owner().getActionContext(),
  getTotal: () => toolbarSnapshot.value?.total || 0,
  isAccountsVisible: () => accountsVisible,
  notify: (message) => props.callbacks.notify?.(message),
  teamBridge: props.teamBridge,
});

const toolbarState = computed(() => {
  void pendingVersion.value;
  const context = list.value?.getActionContext();
  const mixedArchive = context?.archived === 'all';
  const pending = context
    ? Object.fromEntries(
        accountToolbarButtons(mixedArchive).map((button) => [
          button.action,
          props.actions.isPending(button.action, context),
        ]),
      )
    : {};
  pending.reimportSelectedC2a = c2a.value?.isSubmitting === true;
  return {
    selectedCount: toolbarSnapshot.value?.selectedIds.length || 0,
    archived: toolbarSnapshot.value?.archived === 'only',
    mixedArchive,
    pending,
    labels: busyLabels.value,
  };
});

const dispatch = createAccountShellDispatch({
  actions: props.actions,
  callbacks: props.callbacks,
  request: props.request,
  teamJoin: teamCandidate.openTeamJoin,
  removeAcknowledgedSelection: (ids) => owner().removeAcknowledgedSelection(ids),
  emailChange,
  c2a,
  onOpenSales: props.onOpenSales,
  onOpenBulkFromAccounts: props.onOpenBulkFromAccounts,
  onOpenTaskHistory: props.onOpenTaskHistory,
});

async function invoke(action: string, context: AccountActionContext, trigger: HTMLElement | null = null) {
  const promise = dispatch(action, context, trigger);
  ++pendingVersion.value;
  try {
    await promise;
  } finally {
    ++pendingVersion.value;
  }
}

function copyImport(id: string, trigger: HTMLElement) {
  return invoke('account-copy-secret:manual_import_line', owner().getActionContext({ ids: [id] }), trigger);
}

const callbacks: AccountsCallbacks = {
  ...props.callbacks,
  invoke,
  onStateChange: (state) => {
    toolbarSnapshot.value = state;
    props.callbacks.onStateChange?.(state);
  },
  openDetail: (id, row, lease, trigger) => {
    if (!drawer.value) {
      lease.release();
      return;
    }
    drawer.value.open(id, row, lease, trigger);
  },
  closeConsumers: (restoreFocus = true) => {
    drawer.value?.close(restoreFocus);
    liveLog.value?.close();
    props.callbacks.closeConsumers?.(restoreFocus);
  },
};

const detailCallbacks = {
  notify: (message: string) => props.callbacks.notify?.(message),
  syncModalScrollLock: () => props.syncModalScrollLock(),
};

onBeforeUnmount(() => {
  accountsVisible = false;
  teamCandidate.invalidateTeamSelection();
  manualImport.dispose();
  props.actions.dispose();
});

defineExpose({
  setVisible: (value: boolean) => {
    accountsVisible = value;
    if (!value) teamCandidate.invalidateTeamSelection();
    manualImport.setActive(value);
    props.actions.setVisible(value);
    owner().setVisible(value);
  },
  setAccountView: (view: AccountListView) => owner().setViewScope(view),
  enterTeamCandidateMode: teamCandidate.enterTeamCandidateMode,
  clearTeamCandidateMode: teamCandidate.clearTeamCandidateMode,
  refresh: () => owner().refresh(),
  pollStatuses: () => owner().pollStatuses(),
  getAccountSelectionSnapshot: (
    ...args: Parameters<InstanceType<typeof AccountsList>['getAccountSelectionSnapshot']>
  ) => owner().getAccountSelectionSnapshot(...args),
  getActionContext: (...args: Parameters<InstanceType<typeof AccountsList>['getActionContext']>) =>
    owner().getActionContext(...args),
  getRowSnapshot: (id: string) => owner().getRowSnapshot(id),
  openPlanDetailsConsumer: (id: string) => owner().openPlanDetailsConsumer(id),
  removeAcknowledgedSelection: (ids: string[]) => owner().removeAcknowledgedSelection(ids),
  clearSelection: () => owner().clearSelection(),
  setPage: (value: number) => owner().setPage(value),
  updateQuery: (...args: Parameters<InstanceType<typeof AccountsList>['updateQuery']>) =>
    owner().updateQuery(...args),
  openDetail: (id: string, trigger: HTMLElement | null = null) => owner().openDetail(id, trigger),
  closeDetail: (restoreFocus = true) => drawer.value?.close(restoreFocus),
  openLiveLog: (email: string) => liveLog.value?.open(email),
  closeLiveLog: () => liveLog.value?.close(),
  syncToolbarPending: () => {
    ++pendingVersion.value;
  },
  setToolbarBusyLabel: (action: string, label?: string) => {
    const next = { ...busyLabels.value };
    if (label) next[action] = label;
    else delete next[action];
    busyLabels.value = next;
  },
  setCapabilities: (value: AccountToolbarCapabilities) => {
    capabilities.value = value;
  },
  showRegistrationResult: (
    result: Partial<RegistrationReceipt>,
    context: AccountActionContext | null,
    open: (items: readonly RegistrationRetryEntry[]) => void | Promise<void>,
  ) => registrationReceipt.value?.showResult(result, context, open),
  closeEmailChange: (options: { restoreFocus?: boolean } = {}) => emailChange.value?.close(options),
});
</script>
<template>
  <AccountsList ref="list" :adapter="adapter" :api="api" :presentation="presentation" :callbacks="callbacks">
    <template #banner>
      <AccountTeamTargetBanner
        :target-team="teamCandidate.targetTeam.value"
        :visible="toolbarSnapshot?.visible"
        :selected-count="toolbarState.selectedCount"
        :total="toolbarSnapshot?.total || 0"
        :submitting="teamCandidate.submittingTeamSelection.value"
        @submit-selected="teamCandidate.submitSelectedToTargetTeam"
        @submit-filtered="teamCandidate.submitFilteredToTargetTeam"
        @exit="teamCandidate.exitTeamCandidateMode"
      />
    </template>
    <template #actions>
      <div class="ac-actions-row">
        <AccountsToolbar
          :state="toolbarState"
          :capabilities="capabilities"
          :get-context="() => owner().getActionContext()"
          :invoke="invoke"
          :notify="callbacks.notify"
          :on-clear-selection="() => owner().clearSelection()"
        />
        <AccountManualImport :owner="manualImport" :active="accountsVisible" />
      </div>
    </template>
    <template #feedback>
      <AccountOperationReceipts v-if="actions.receipts" :receipts="actions.receipts" />
    </template>
  </AccountsList>
  <AccountDetail
    ref="drawer"
    :api="detailApi"
    :presentation="resolvedDetailPresentation"
    :callbacks="detailCallbacks"
    @copy-import="copyImport"
  />
  <AccountLiveLogDialog ref="liveLog" :request="props.request" :on-done="() => owner().refresh()" />
  <EmailChange ref="emailChange" :deps="emailChangeDependencies" />
  <C2aReimport ref="c2a" :deps="c2aDependencies" />
  <RegistrationRetryReceipt ref="registrationReceipt" :notify="callbacks.notify" />
</template>
