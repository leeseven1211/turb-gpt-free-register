<script setup lang="ts">
import MobileListTools from '../../components/MobileListTools.vue';
import TableState from '../../components/TableState.vue';
import { useTeamTableTools } from './useTeamTableTools';
import { useColumnWidths } from '../../shared/useColumnWidths';
import type { TeamDecimalId, TeamInvitationDTO, TeamsHostCallbacks } from './contracts';
import type { TeamInvitationFacets, TeamInvitationFilters } from '../../api/teams/invitationRead';
import TeamInvitationsFilters from './TeamInvitationsFilters.vue';
import TeamInvitationRow from './TeamInvitationRow.vue';

const props = defineProps<{
  items: TeamInvitationDTO[];
  filters: TeamInvitationFilters;
  facets: TeamInvitationFacets;
  selectedIds: Set<TeamDecimalId>;
  actingIds: Set<TeamDecimalId>;
  loading: boolean;
  error: string;
  isFiltered: boolean;
  visible: boolean;
  openFilter: string | null;
  pageSelected: boolean;
  pageIndeterminate: boolean;
  formatDateTime: TeamsHostCallbacks['formatDateTime'];
}>();
const { mobileFilters, selection } = useTeamTableTools(
  props,
  '全选当前页邀请记录',
  () => !props.items.length,
);
const emit = defineEmits<{
  'select-page': [checked: boolean];
  filter: [value: string | null];
  business: [field: 'invitationState' | 'membershipState', value: string];
  execution: [field: 'executionStatus' | 'stage', value: string];
  'clear-business': [];
  'clear-execution': [];
  'clear-filters': [];
  refresh: [];
  select: [row: TeamInvitationDTO, checked: boolean];
  continue: [row: TeamInvitationDTO];
  retry: [row: TeamInvitationDTO];
  task: [taskId: TeamDecimalId, runId?: TeamDecimalId | null];
  account: [accountId: TeamDecimalId];
}>();
// 严格 6 列：目标账号 | 业务事实 | 执行与阶段 | 结果摘要 | 时间 | 操作
const {
  widths,
  total: tableWidth,
  resize,
  resizeWithKeyboard,
} = useColumnWidths({
  defaults: [215, 132, 154, 178, 152, 198],
  storageKey: 'turb_team_invitations_column_widths_v2',
  min: 90,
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
    aria-label="邀请与入组表格，可横向滚动"
    :aria-busy="loading"
  >
    <table
      class="ui-table ui-table--sticky-end ui-table--cards"
      :style="{ '--ui-table-width': `${tableWidth}px` }"
    >
      <caption class="ui-sr-only">
        工作区邀请记录与入组状态（严格六列）
      </caption>
      <colgroup>
        <col v-for="(width, idx) in widths" :key="idx" :style="{ width: `${width}px` }" />
      </colgroup>
      <TeamInvitationsFilters
        :filters="filters"
        :facets="facets"
        :visible="visible"
        :open-filter="openFilter"
        :selection="selection"
        :mobile-filters="mobileFilters"
        @select-page="emit('select-page', $event)"
        @filter="emit('filter', $event)"
        @business="(field, value) => emit('business', field, value)"
        @execution="(field, value) => emit('execution', field, value)"
        @clear-business="emit('clear-business')"
        @clear-execution="emit('clear-execution')"
        @resize="resize"
        @nudge="resizeWithKeyboard"
      />
      <tbody>
        <TeamInvitationRow
          v-for="row in items"
          :key="row.id"
          :row="row"
          :selected="selectedIds.has(row.id)"
          :acting="actingIds.has(row.id)"
          :format-date-time="formatDateTime"
          @select="(item, checked) => emit('select', item, checked)"
          @continue="emit('continue', $event)"
          @retry="emit('retry', $event)"
          @task="(id, runId) => emit('task', id, runId)"
          @account="emit('account', $event)"
        />
        <TableState
          v-if="!items.length"
          :colspan="6"
          :loading="loading"
          :error="error"
          loading-title="正在加载邀请与入组记录"
          loading-text="同步当前工作区的远端邀请与入组进度"
          error-title="加载邀请记录失败"
          :title="isFiltered ? '没有匹配的邀请记录' : '暂无邀请与入组记录'"
          :text="
            isFiltered
              ? '可调整搜索或筛选条件后重试。'
              : '可通过「加入账号」或「邀请外部账号」发起邀请，也可同步工作区读取已有邀请。'
          "
          retry-label="重试"
          @retry="emit('refresh')"
        >
          <button
            v-if="!loading && !error && isFiltered"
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
