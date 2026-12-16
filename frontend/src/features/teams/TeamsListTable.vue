<script setup lang="ts">
import MobileListTools from '../../components/MobileListTools.vue';
import TableState from '../../components/TableState.vue';
import type { TeamWorkspaceFacets, TeamWorkspaceFilters } from '../../api/teams/workspaceQueries';
import { useTeamTableTools } from './useTeamTableTools';
import { useColumnWidths } from '../../shared/useColumnWidths';
import type { TeamDTO, TeamDecimalId, TeamsHostCallbacks } from './contracts';
import TeamsListFilters from './TeamsListFilters.vue';
import TeamListRow from './TeamListRow.vue';

const props = defineProps<{
  items: TeamDTO[];
  filters: Pick<TeamWorkspaceFilters, 'role' | 'lastSyncStatus'>;
  facets: TeamWorkspaceFacets;
  selectedIds: Set<TeamDecimalId>;
  syncingIds: Set<TeamDecimalId>;
  loading: boolean;
  error: string;
  isFiltered: boolean;
  visible: boolean;
  openFilter: string | null;
  openActionId: TeamDecimalId | null;
  deleteOpen: boolean;
  pageSelected: boolean;
  pageIndeterminate: boolean;
  formatDateTime: TeamsHostCallbacks['formatDateTime'];
}>();
const { mobileFilters, selection } = useTeamTableTools(props, '全选当前页工作区', () => !props.items.length);
const emit = defineEmits<{
  'open-detail': [teamId: TeamDecimalId, section?: 'members' | 'invitations'];
  'open-join': [team: TeamDTO];
  select: [teamId: TeamDecimalId, checked: boolean];
  sync: [team: TeamDTO];
  menu: [teamId: TeamDecimalId | null];
  tasks: [team: TeamDTO];
  edit: [team: TeamDTO];
  'change-manager': [team: TeamDTO];
  delete: [team: TeamDTO];
  task: [taskId: TeamDecimalId, runId?: TeamDecimalId | null];
  account: [accountId: TeamDecimalId];
  'select-page': [checked: boolean];
  role: [value: string];
  'sync-status': [value: string];
  filter: [value: string | null];
  'close-menu': [];
  refresh: [];
  'clear-filters': [];
  'open-bind': [];
}>();
const {
  widths,
  total: tableWidth,
  resize,
  resizeWithKeyboard,
} = useColumnWidths({
  defaults: [36, 194, 174, 72, 72, 62, 144, 152, 200],
  storageKey: 'turb_teams_list_column_widths_v2',
  min: 36,
  max: 640,
});
</script>
<template>
  <MobileListTools :breakpoint="680" v-bind="selection" @change="emit('select-page', $event)">
    <div ref="mobileFilters" style="display: contents"></div>
  </MobileListTools>
  <div
    class="ui-table-wrap ui-table-scroll"
    tabindex="0"
    aria-label="Team 工作区表格，可横向滚动"
    :aria-busy="loading"
    @scroll="emit('close-menu')"
  >
    <table
      class="ui-table ui-table--sticky-end ui-table--cards"
      :style="{ '--ui-table-width': `${tableWidth}px` }"
    >
      <caption class="ui-sr-only">
        已绑定的 ChatGPT Team 工作区列表
      </caption>
      <colgroup>
        <col v-for="(width, idx) in widths" :key="idx" :style="{ width: `${width}px` }" />
      </colgroup>
      <TeamsListFilters
        :filters="filters"
        :facets="facets"
        :visible="visible"
        :open-filter="openFilter"
        :selection="selection"
        :mobile-filters="mobileFilters"
        @select-page="emit('select-page', $event)"
        @role="emit('role', $event)"
        @sync-status="emit('sync-status', $event)"
        @filter="emit('filter', $event)"
        @resize="resize"
        @nudge="resizeWithKeyboard"
      />
      <tbody>
        <TeamListRow
          v-for="team in items"
          :key="team.id"
          :team="team"
          :selected="selectedIds.has(team.id)"
          :syncing="syncingIds.has(team.id)"
          :visible="visible"
          :open-action-id="openActionId"
          :delete-open="deleteOpen"
          :format-date-time="formatDateTime"
          @open-detail="(id, section) => emit('open-detail', id, section)"
          @open-join="emit('open-join', $event)"
          @select="(id, checked) => emit('select', id, checked)"
          @sync="emit('sync', $event)"
          @menu="emit('menu', $event)"
          @tasks="emit('tasks', $event)"
          @edit="emit('edit', $event)"
          @change-manager="emit('change-manager', $event)"
          @delete="emit('delete', $event)"
          @task="(id, runId) => emit('task', id, runId)"
          @account="emit('account', $event)"
        />
        <TableState
          v-if="!items.length"
          :colspan="9"
          :loading="loading"
          :error="error"
          loading-title="正在加载 Team 工作区"
          loading-text="获取已绑定的工作区、成员快照与同步状态"
          error-title="加载工作区列表失败"
          :title="isFiltered ? '没有匹配的工作区' : '还没有绑定的 Team 工作区'"
          :text="
            isFiltered
              ? '可调整搜索关键词或清除筛选条件后再试。'
              : '选择一个已有 ChatGPT Team 管理权的主账号完成探测与绑定，即可统一管理成员、席位并自动批量拉人。'
          "
          retry-label="重试"
          @retry="emit('refresh')"
        >
          <button
            v-if="!loading && !error && !isFiltered"
            type="button"
            class="tm-btn tm-btn--primary"
            @click="emit('open-bind')"
          >
            绑定已有 Team
          </button>
          <button
            v-else-if="!loading && !error && isFiltered"
            type="button"
            class="tm-btn tm-btn--sm"
            @click="emit('clear-filters')"
          >
            清除筛选条件
          </button>
        </TableState>
      </tbody>
    </table>
  </div>
</template>
