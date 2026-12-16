<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { useNativeDialog } from '../../shared/useNativeDialog';
import type { TeamDTO } from './contracts';
import { useTeamCandidatesQuery } from './useTeamCandidatesQuery';
import { useTeamCandidateSelection } from './useTeamCandidateSelection';
import { useTeamCandidateResolve } from './useTeamCandidateResolve';
import { useTeamVisibility } from './useTeamVisibility';
import TeamCandidateFilters from './TeamCandidateFilters.vue';
import TeamCandidatePastePanel from './TeamCandidatePastePanel.vue';
import TeamCandidateList from './TeamCandidateList.vue';

const props = defineProps<{
  open: boolean;
  api: TeamsApi;
  team: TeamDTO | null;
  visible: boolean;
}>();

const emit = defineEmits<{
  close: [];
  confirmCandidates: [payload: { accountIds: string[]; expectedEmails: Record<string, string> }];
  openAdvancedInAccounts: [team: { team_id: string; effective_name: string }];
  notify: [message: string];
}>();

const dialogRef = ref<HTMLDialogElement>();
const isActiveDialog = useTeamVisibility(() => props.open && props.visible);
useNativeDialog(
  dialogRef,
  () => isActiveDialog.value,
  () => props.visible,
);

const query = useTeamCandidatesQuery(props, isActiveDialog);
const {
  searchDraft,
  scopeUnassignedOnly,
  filterHasToken,
  filterHasPassword,
  filterTotpEnabled,
  filterIncludeArchived,
  page,
  total,
  loading,
  loadError,
  items,
  totalPages,
  fetchCandidates,
  applyFilters,
  clearSearch,
  goPage,
  setSearchDraft,
  submitSearch,
  compositionStart,
  compositionEnd,
} = query;
const selection = useTeamCandidateSelection(items);
const {
  selectedIds,
  expectedEmails,
  selectedSet,
  selectableOnPage,
  allPageSelectableChecked,
  clearSelection,
  toggleCandidate,
  toggleSelectAllPage,
} = selection;
const resolver = useTeamCandidateResolve(props, isActiveDialog, selection.addSelection, (message) =>
  emit('notify', message),
);
const { showPastePanel, pasteText, resolving, resolveError, resolveSummary, resolvePastedValues } = resolver;

function abortRequests() {
  query.abortCandidates();
  resolver.abortResolve();
}

function resetState() {
  query.resetCandidates();
  resolver.resetResolve();
  clearSelection();
}

function openAdvancedAccounts() {
  if (!props.team) return;
  emit('openAdvancedInAccounts', {
    team_id: props.team.id,
    effective_name: props.team.display_name || props.team.name || props.team.workspace_id,
  });
}

function confirmNext() {
  if (!selectedIds.value.length) return;
  emit('confirmCandidates', {
    accountIds: [...selectedIds.value],
    expectedEmails: { ...expectedEmails },
  });
}

function requestClose() {
  abortRequests();
  emit('close');
}

function onBackdropClick(event: MouseEvent) {
  const dialog = dialogRef.value;
  if (!dialog || event.target !== dialog) return;
  const rect = dialog.getBoundingClientRect();
  if (rect.width === 0 && rect.height === 0) {
    requestClose();
    return;
  }
  if (
    event.clientX < rect.left ||
    event.clientX > rect.right ||
    event.clientY < rect.top ||
    event.clientY > rect.bottom
  ) {
    requestClose();
  }
}

watch(
  isActiveDialog,
  (active) => {
    if (active) query.resumeCandidates();
    else abortRequests();
  },
  { flush: 'sync' },
);

watch(
  [() => props.open, () => props.team?.id],
  () => {
    resetState();
    if (isActiveDialog.value) query.resumeCandidates();
  },
  { immediate: true },
);

onBeforeUnmount(() => {
  abortRequests();
});
</script>

<template>
  <dialog
    ref="dialogRef"
    class="tm-dialog tm-dialog--xl"
    aria-labelledby="teamCandidatePickerTitle"
    :aria-busy="loading || resolving"
    @cancel.prevent="requestClose"
    @click="onBackdropClick"
  >
    <div class="tm-dialog__head">
      <div>
        <p class="tm-dialog__kicker">CANDIDATE PICKER</p>
        <h3 id="teamCandidatePickerTitle" class="tm-dialog__title">选择待加入账号</h3>
        <p class="tm-dialog__desc">
          <template v-if="team">
            目标 Team：<strong>{{ team.display_name || team.name || team.workspace_id }}</strong> （<span
              class="tm-mono"
              >{{ team.workspace_id }}</span
            >），默认聚焦未归属任何 Team 的账号。
          </template>
        </p>
      </div>
      <div style="display: flex; align-items: center; gap: 8px">
        <button
          type="button"
          class="tm-btn tm-btn--soft tm-btn--sm"
          :disabled="!team"
          @click="openAdvancedAccounts"
        >
          去账号页高级筛选选人 →
        </button>
        <button type="button" class="tm-dialog__close" aria-label="关闭候选选人器" @click="requestClose">
          ×
        </button>
      </div>
    </div>

    <div class="tm-dialog__body">
      <TeamCandidateFilters
        :search-draft="searchDraft"
        v-model:scope-unassigned-only="scopeUnassignedOnly"
        v-model:filter-has-token="filterHasToken"
        v-model:filter-has-password="filterHasPassword"
        v-model:filter-totp-enabled="filterTotpEnabled"
        v-model:filter-include-archived="filterIncludeArchived"
        v-model:show-paste-panel="showPastePanel"
        @search-input="setSearchDraft"
        @submit-search="submitSearch"
        @composition-start="compositionStart"
        @composition-end="compositionEnd"
        @apply-filters="applyFilters"
        @clear="clearSearch"
      />

      <TeamCandidatePastePanel
        v-if="showPastePanel"
        v-model:paste-text="pasteText"
        :resolving="resolving"
        :resolve-error="resolveError"
        :resolve-summary="resolveSummary"
        :selected-set="selectedSet"
        @resolve="resolvePastedValues"
        @toggle-candidate="toggleCandidate"
      />

      <TeamCandidateList
        :items="items"
        :loading="loading"
        :load-error="loadError"
        :page="page"
        :total="total"
        :total-pages="totalPages"
        :selected-set="selectedSet"
        :selectable-on-page="selectableOnPage"
        :all-page-selectable-checked="allPageSelectableChecked"
        @retry="fetchCandidates"
        @toggle-candidate="toggleCandidate"
        @toggle-select-all-page="toggleSelectAllPage"
        @go-page="goPage"
      />
    </div>

    <div class="tm-dialog__foot">
      <div style="display: flex; align-items: center; gap: 10px">
        <strong class="tm-tabular">已选 {{ selectedIds.length }} 个候选账号</strong>
        <button type="button" class="tm-link-btn" :disabled="!selectedIds.length" @click="clearSelection">
          清空已选
        </button>
      </div>
      <div class="tm-dialog__foot-right">
        <button type="button" class="tm-btn" @click="requestClose">取消</button>
        <button
          type="button"
          class="tm-btn tm-btn--primary"
          :disabled="!selectedIds.length"
          @click="confirmNext"
        >
          下一步：本地预览与席位核对
        </button>
      </div>
    </div>
  </dialog>
</template>
