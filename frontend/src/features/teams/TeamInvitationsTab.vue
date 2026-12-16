<script setup lang="ts">
import { ref } from 'vue';
import type { TeamsApi } from '../../api/teams';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import ListPagination from '../../components/ListPagination.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import type { TeamDecimalId, TeamsHostCallbacks } from './contracts';
import { useTeamInvitationsList } from './useTeamInvitationsList';
import { useTeamInvitationActions } from './useTeamInvitationActions';
import TeamInvitationsTable from './TeamInvitationsTable.vue';

const props = defineProps<{
  api: TeamsApi;
  teamId: TeamDecimalId;
  visible: boolean;
  callbacks: TeamsHostCallbacks;
  joinRequestId?: string;
}>();

const emit = defineEmits<{
  'refresh-team': [];
  'clear-join-request': [];
}>();

const openFilter = ref<string | null>(null);
const refreshTeam = () => emit('refresh-team');
const list = useTeamInvitationsList(props, {
  clearJoinRequest: () => emit('clear-join-request'),
  refreshTeam,
  closeFilters: () => {
    openFilter.value = null;
  },
});
const {
  query,
  searchDraft,
  loading,
  bulkBusy,
  error,
  items,
  total,
  facets,
  selectedIds,
  actingIds,
  pageSelected,
  pageIndeterminate,
  showBulkContinue,
  bulkRetryLabel,
  activeFilterChips,
  isFiltered,
  toggleSelectAllPage,
  toggleSelectRow,
  clearSelection,
  fetchInvitations,
  removeFilter,
  clearAllFilters,
  clearSearch,
  applyBusinessFilter,
  applyExecutionFilter,
  handlePageChange,
  handleSizeChange,
  submitSearch,
  setSearchDraft,
  compositionStart,
  compositionEnd,
  clearBusinessFilters,
  clearExecutionFilters,
} = list;
const { handleContinueRow, handleRetryRow, handleBulkContinue, handleBulkRetry } = useTeamInvitationActions(
  props,
  list,
  refreshTeam,
);

defineExpose({ refresh: () => fetchInvitations() });
</script>

<template>
  <section class="ui-list" aria-label="邀请与入组记录">
    <ListToolbar :filtered="isFiltered">
      <span class="ui-list-count">
        共 {{ total.toLocaleString() }} 条邀请记录
        <small v-if="selectedIds.size">已选 {{ selectedIds.size }} 项</small>
      </span>

      <div class="tm-search-box">
        <svg class="tm-search-box__icon" viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="7" cy="7" r="4.5" />
          <path d="m10.5 10.5 3 3" />
        </svg>
        <input
          :value="searchDraft"
          type="search"
          aria-label="搜索邀请记录"
          placeholder="搜索邮箱 / 本地账号 ID"
          @input="setSearchDraft"
          @keydown.enter="submitSearch"
          @compositionstart="compositionStart"
          @compositionend="compositionEnd"
        />
        <button
          v-if="searchDraft"
          type="button"
          class="tm-search-box__clear"
          aria-label="清空搜索"
          @click="clearSearch"
        >
          ×
        </button>
      </div>

      <ListFilterSummary :items="activeFilterChips" @remove="removeFilter" />

      <template #actions>
        <button
          v-if="showBulkContinue"
          type="button"
          class="tm-btn tm-btn--soft"
          :disabled="!selectedIds.size || bulkBusy"
          @click="void handleBulkContinue()"
        >
          {{ bulkBusy ? '处理中…' : '批量继续加入' }}
        </button>
        <button
          type="button"
          class="tm-btn"
          :disabled="!selectedIds.size || bulkBusy"
          @click="void handleBulkRetry()"
        >
          {{ bulkRetryLabel }}
        </button>
        <button
          type="button"
          class="tm-btn ui-refresh-button"
          :disabled="loading"
          @click="void fetchInvitations()"
        >
          {{ loading ? '刷新中…' : '刷新' }}
        </button>
      </template>
    </ListToolbar>

    <div v-if="selectedIds.size" class="ui-list-bulkbar">
      <span class="ui-list-bulkbar__count">已跨页选中 {{ selectedIds.size }} 条邀请记录</span>
      <button type="button" class="tm-btn tm-btn--ghost tm-btn--sm" @click="clearSelection">清空选择</button>
    </div>

    <TeamInvitationsTable
      :items="items"
      :filters="query.filters"
      :facets="facets"
      :selected-ids="selectedIds"
      :acting-ids="actingIds"
      :loading="loading"
      :error="error"
      :is-filtered="isFiltered"
      :visible="visible"
      :open-filter="openFilter"
      :page-selected="pageSelected"
      :page-indeterminate="pageIndeterminate"
      :format-date-time="(value) => callbacks.formatDateTime(value)"
      @select-page="toggleSelectAllPage"
      @select="toggleSelectRow"
      @filter="openFilter = $event"
      @business="applyBusinessFilter"
      @execution="applyExecutionFilter"
      @clear-business="clearBusinessFilters"
      @clear-execution="clearExecutionFilters"
      @clear-filters="clearAllFilters"
      @refresh="void fetchInvitations()"
      @continue="void handleContinueRow($event)"
      @retry="void handleRetryRow($event)"
      @task="(id, runId) => callbacks.openTask(id, runId)"
      @account="(id) => callbacks.openAccountDetail(id)"
    />

    <ListPagination
      :page="query.page"
      :size="query.pageSize"
      :total="total"
      :busy="loading"
      label="邀请记录分页"
      @update:page="handlePageChange"
      @update:size="handleSizeChange"
    />
  </section>
</template>
