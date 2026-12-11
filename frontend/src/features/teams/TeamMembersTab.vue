<script setup lang="ts">
import { ref } from 'vue';
import type { TeamsApi } from '../../api/teams';
import ListFilterSummary from '../../components/ListFilterSummary.vue';
import ListPagination from '../../components/ListPagination.vue';
import ListToolbar from '../../components/ListToolbar.vue';
import TeamMemberRolesModal from './TeamMemberRolesModal.vue';
import TeamMembersTable from './TeamMembersTable.vue';
import { canChangeTeamMemberRole, type TeamDTO, type TeamDecimalId, type TeamMemberDTO, type TeamsHostCallbacks, type TeamSyncActionResponse } from './contracts';
import { useTeamMembersList } from './useTeamMembersList';

const props = defineProps<{
  api: TeamsApi;
  teamId: TeamDecimalId;
  team?: TeamDTO | null;
  visible: boolean;
  callbacks: TeamsHostCallbacks;
}>();
const emit = defineEmits<{
  'role-change-accepted': [receipt: TeamSyncActionResponse];
  'member-leave-accepted': [receipt: TeamSyncActionResponse];
}>();

const openFilter = ref<string | null>(null);
const roleTargets = ref<TeamMemberDTO[]>([]);
const roleModalOpen = ref(false);
const memberAction = ref<'roles' | 'leave'>('roles');
const list = useTeamMembersList(props, {
  closeFilters: () => { openFilter.value = null; },
  closeRoleModal: () => { roleModalOpen.value = false; },
  resetRoleTargets: () => { roleTargets.value = []; },
});
const {
  query, searchDraft, loading, error, items, total, facets, selectedIds, selectedMembers, selectableMembers,
  pageSelected, pageIndeterminate, activeFilterChips, isFiltered, clearSelection, toggleSelectAllPage, toggleSelectRow,
  removeFilter, clearAllFilters, applyLinked, applyRole, applyMembershipState, clearSearch,
  handlePageChange, handleSizeChange, fetchMembers, submitSearch, setSearchDraft, compositionStart, compositionEnd,
} = list;
function openRoleModal(members: TeamMemberDTO[]): void {
  memberAction.value = 'roles';
  roleTargets.value = members.filter(canChangeTeamMemberRole);
  roleModalOpen.value = roleTargets.value.length > 0;
}

function openLeaveModal(members: TeamMemberDTO[]): void {
  memberAction.value = 'leave';
  roleTargets.value = [...members];
  roleModalOpen.value = roleTargets.value.length > 0;
}

function handleRoleAccepted(receipt: TeamSyncActionResponse): void {
  clearSelection();
  if (memberAction.value === 'leave') {
    props.callbacks.notify(`已受理 ${roleTargets.value.length} 名成员的退出请求，可在任务中心查看逐项结果`);
    emit('member-leave-accepted', receipt);
  } else {
    props.callbacks.notify(`已受理 ${roleTargets.value.length} 名成员的角色调整，可在任务中心查看逐项结果`);
    emit('role-change-accepted', receipt);
  }
}

defineExpose({ refresh: (options?: { silent?: boolean }) => fetchMembers(options) });
</script>

<template>
  <section class="ui-list" aria-label="工作区成员列表">
    <ListToolbar :filtered="isFiltered">
      <span class="ui-list-count">共 {{ total.toLocaleString() }} 名成员</span>

      <div class="tm-search-box">
        <svg class="tm-search-box__icon" viewBox="0 0 16 16" aria-hidden="true">
          <circle cx="7" cy="7" r="4.5" />
          <path d="m10.5 10.5 3 3" />
        </svg>
        <input
          :value="searchDraft"
          type="search"
          aria-label="搜索工作区成员"
          placeholder="搜索邮箱 / 显示名 / 本地 ID"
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
          :disabled="loading || !selectedMembers.length"
          @click="openRoleModal(selectedMembers)"
        >
          批量调整角色
        </button>
        <button
          type="button"
          class="tm-btn tm-btn--danger"
          :disabled="loading || !selectedMembers.length"
          @click="openLeaveModal(selectedMembers)"
        >
          批量退出工作区
        </button>
        <button
          type="button"
          class="tm-btn ui-refresh-button"
          :disabled="loading"
          @click="void fetchMembers()"
        >
          {{ loading ? '刷新中…' : '刷新' }}
        </button>
      </template>
    </ListToolbar>

    <div v-if="selectedMembers.length" class="ui-list-bulkbar">
      <span class="ui-list-bulkbar__count">当前页已选 {{ selectedMembers.length }} 名成员，翻页或筛选后清空</span>
      <button type="button" class="tm-btn tm-btn--ghost tm-btn--sm" @click="clearSelection">清空选择</button>
    </div>

    <TeamMembersTable :items="items" :team="team" :filters="query.filters" :facets="facets" :selected-ids="selectedIds"
      :visible="visible" :open-filter="openFilter" :loading="loading" :error="error" :is-filtered="isFiltered"
      :selectable-count="selectableMembers.length" :page-selected="pageSelected" :page-indeterminate="pageIndeterminate"
      :format-date-time="value => callbacks.formatDateTime(value)"
      @select-page="toggleSelectAllPage" @select="toggleSelectRow" @linked="applyLinked" @role="applyRole"
      @membership="applyMembershipState" @filter="openFilter = $event" @roles="openRoleModal" @leave="openLeaveModal"
      @account="id => callbacks.openAccountDetail(id)" @task="(id, runId) => callbacks.openTask(id, runId)"
      @refresh="void fetchMembers()" @clear-filters="clearAllFilters" />

    <ListPagination
      :page="query.page"
      :size="query.pageSize"
      :total="total"
      :busy="loading"
      label="成员列表分页"
      @update:page="handlePageChange"
      @update:size="handleSizeChange"
    />
    <TeamMemberRolesModal
      :api="api"
      :team-id="teamId"
      :manager-account-id="team?.manager_account.id"
      :members="roleTargets"
      :open="roleModalOpen"
      :visible="visible"
      :action="memberAction"
      @close="roleModalOpen = false"
      @accepted="handleRoleAccepted"
    />
  </section>
</template>
