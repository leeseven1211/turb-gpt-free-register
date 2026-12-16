<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue';
import type { TeamsApi } from '../../api/teams';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import ListPagination from '../../components/ListPagination.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import type { TeamDTO, TeamDecimalId, TeamsHostCallbacks } from './contracts';
import { teamDisplayName } from './statusLabels';
import { useTeamsList } from './useTeamsList';
import { useTeamsListActions } from './useTeamsListActions';
import TeamsListTable from './TeamsListTable.vue';
import TeamDeleteModal from './TeamDeleteModal.vue';

const props = defineProps<{
  api: TeamsApi;
  visible: boolean;
  callbacks: TeamsHostCallbacks;
}>();

const emit = defineEmits<{
  'open-detail': [teamId: TeamDecimalId, section?: 'members' | 'invitations'];
  'open-bind': [];
  'open-edit': [team: TeamDTO];
  'open-change-manager': [team: TeamDTO];
  'open-join': [team: TeamDTO];
}>();

const openFilter = ref<string | null>(null);
const openActionId = ref<TeamDecimalId | null>(null);
const deleteTarget = ref<TeamDTO | null>(null);
const listRootRef = ref<HTMLElement | null>(null);
let deleteOpener: HTMLElement | null = null;

function closeMenu(): void {
  openActionId.value = null;
}
function handlePageScroll(event: Event): void {
  if (event.target instanceof Element && event.target.closest('.tm-list-menu__panel')) return;
  closeMenu();
}

onMounted(() => {
  window.addEventListener('scroll', handlePageScroll, true);
  window.addEventListener('resize', closeMenu);
});
const list = useTeamsList(props, {
  closeMenu,
  closeFilters: () => {
    openFilter.value = null;
  },
  onResult: (items) => {
    if (openActionId.value && !items.some((team) => team.id === openActionId.value)) closeMenu();
  },
  onHidden: () => {
    closeMenu();
    deleteTarget.value = null;
  },
});
const {
  query,
  searchDraft,
  loading,
  error,
  items,
  total,
  facets,
  selectedIds,
  pageSelected,
  pageIndeterminate,
  activeFilterChips,
  isFiltered,
  toggleSelectAllPage,
  toggleSelectRow,
  clearSelection,
  removeFilter,
  clearAllFilters,
  clearSearch,
  applyRoleFilter,
  applySyncStatusFilter,
  handlePageChange,
  handleSizeChange,
  fetchList,
  submitSearch,
  setSearchDraft,
  compositionStart,
  compositionEnd,
} = list;
const { bulkSyncing, syncingIds, handleSyncOne, handleBulkSync } = useTeamsListActions(props, list);

function handleOpenTasksFromMenu(team: TeamDTO): void {
  closeMenu();
  props.callbacks.openTasksForTeam(team.id, teamDisplayName(team));
}

function handleEditFromMenu(team: TeamDTO): void {
  closeMenu();
  emit('open-edit', team);
}

function handleChangeManagerFromMenu(team: TeamDTO): void {
  closeMenu();
  emit('open-change-manager', team);
}

function openDelete(team: TeamDTO): void {
  deleteOpener = listRootRef.value?.querySelector<HTMLElement>(`[data-team-more="${team.id}"]`) ?? null;
  closeMenu();
  deleteTarget.value = { ...team };
}

function closeDelete(): void {
  deleteTarget.value = null;
  void nextTick(() => {
    if (props.visible) {
      const target = deleteOpener?.isConnected
        ? deleteOpener
        : listRootRef.value?.querySelector<HTMLElement>('.ui-table-scroll');
      target?.focus();
    }
    deleteOpener = null;
  });
}

async function handleDeleted(teamId: TeamDecimalId): Promise<void> {
  const name = deleteTarget.value ? teamDisplayName(deleteTarget.value) : teamId;
  list.removeDeleted(teamId);
  props.callbacks.notify(`已删除工作区「${name}」的本地管理记录`);
  await fetchList();
}

onBeforeUnmount(() => {
  window.removeEventListener('scroll', handlePageScroll, true);
  window.removeEventListener('resize', closeMenu);
});

defineExpose({
  refresh: (options?: { silent?: boolean }) =>
    fetchList({ silent: options?.silent, includeFacets: !options?.silent }),
});
</script>

<template>
  <div ref="listRootRef" class="tm-root">
    <!-- 主列表面板 -->
    <section class="ui-list" aria-label="Team 工作区列表">
      <ListToolbar :filtered="isFiltered">
        <span class="ui-list-count">
          共 {{ total.toLocaleString() }} 个工作区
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
            aria-label="搜索工作区"
            placeholder="搜索名称 / workspace_id / 母号邮箱"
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
            type="button"
            class="tm-btn"
            :disabled="!selectedIds.size || bulkSyncing"
            @click="void handleBulkSync()"
          >
            {{ bulkSyncing ? '同步提交中…' : '同步选中' }}
          </button>
          <button
            type="button"
            class="tm-btn ui-refresh-button"
            :disabled="loading"
            @click="void fetchList()"
          >
            {{ loading ? '刷新中…' : '刷新' }}
          </button>
          <button type="button" class="tm-btn tm-btn--primary" @click="emit('open-bind')">
            绑定已有 Team
          </button>
        </template>
      </ListToolbar>

      <div v-if="selectedIds.size" class="ui-list-bulkbar">
        <span class="ui-list-bulkbar__count">已跨页选中 {{ selectedIds.size }} 个工作区</span>
        <button type="button" class="tm-btn tm-btn--ghost tm-btn--sm" @click="clearSelection">
          清空选择
        </button>
      </div>

      <TeamsListTable
        :items="items"
        :filters="query.filters"
        :facets="facets"
        :selected-ids="selectedIds"
        :syncing-ids="syncingIds"
        :loading="loading"
        :error="error"
        :is-filtered="isFiltered"
        :visible="visible"
        :open-filter="openFilter"
        :open-action-id="openActionId"
        :delete-open="Boolean(deleteTarget)"
        :page-selected="pageSelected"
        :page-indeterminate="pageIndeterminate"
        :format-date-time="(value) => callbacks.formatDateTime(value)"
        @select-page="toggleSelectAllPage"
        @select="toggleSelectRow"
        @role="applyRoleFilter"
        @sync-status="applySyncStatusFilter"
        @filter="openFilter = $event"
        @close-menu="closeMenu"
        @refresh="void fetchList()"
        @clear-filters="clearAllFilters"
        @open-bind="emit('open-bind')"
        @open-detail="(id, section) => emit('open-detail', id, section)"
        @open-join="emit('open-join', $event)"
        @sync="void handleSyncOne($event)"
        @menu="openActionId = $event"
        @tasks="handleOpenTasksFromMenu"
        @edit="handleEditFromMenu"
        @change-manager="handleChangeManagerFromMenu"
        @delete="openDelete"
        @task="(id, runId) => callbacks.openTask(id, runId)"
        @account="(id) => callbacks.openAccountDetail(id)"
      />

      <ListPagination
        :page="query.page"
        :size="query.pageSize"
        :total="total"
        :busy="loading"
        label="Team 工作区列表分页"
        @update:page="handlePageChange"
        @update:size="handleSizeChange"
      />
    </section>
    <TeamDeleteModal
      :api="api"
      :team="deleteTarget"
      :open="Boolean(deleteTarget)"
      :visible="visible"
      @close="closeDelete"
      @deleted="void handleDeleted($event)"
      @conflict="void fetchList({ silent: true })"
    />
  </div>
</template>
