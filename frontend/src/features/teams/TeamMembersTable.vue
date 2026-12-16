<script setup lang="ts">
import MobileListTools from '../../components/MobileListTools.vue';
import TableState from '../../components/TableState.vue';
import { useTeamTableTools } from './useTeamTableTools';
import { useColumnWidths } from '../../shared/useColumnWidths';
import {
  canChangeTeamMemberRole,
  teamMemberLeaveReason,
  teamMemberRemoveReason,
  type TeamDTO,
  type TeamDecimalId,
  type TeamMemberDTO,
  type TeamFacets,
  type TeamsHostCallbacks,
} from './contracts';
import TeamMembersFilters from './TeamMembersFilters.vue';
import type { TeamMemberFilters } from './teamMemberFilters';
import {
  teamMembershipLabel,
  teamMembershipTone,
  teamRoleLabel,
  teamRoleTone,
  type BadgeTone,
} from './statusLabels';

const props = defineProps<{
  items: TeamMemberDTO[];
  team?: TeamDTO | null;
  filters: TeamMemberFilters;
  facets: TeamFacets;
  selectedIds: Set<TeamDecimalId>;
  visible: boolean;
  openFilter: string | null;
  loading: boolean;
  error: string;
  selectableCount: number;
  pageSelected: boolean;
  pageIndeterminate: boolean;
  isFiltered: boolean;
  formatDateTime: TeamsHostCallbacks['formatDateTime'];
}>();
const { mobileFilters, selection } = useTeamTableTools(
  props,
  '全选当前页可调整角色的成员',
  () => props.loading || !props.selectableCount,
);
const emit = defineEmits<{
  'select-page': [checked: boolean];
  select: [member: TeamMemberDTO, checked: boolean];
  linked: [value: 'all' | 'linked' | 'unlinked'];
  role: [value: string];
  membership: [value: string];
  filter: [value: string | null];
  account: [id: TeamDecimalId];
  task: [id: TeamDecimalId, runId?: TeamDecimalId | null];
  roles: [members: TeamMemberDTO[]];
  leave: [members: TeamMemberDTO[]];
  remove: [members: TeamMemberDTO[]];
  refresh: [];
  'clear-filters': [];
}>();
const {
  widths,
  total: tableWidth,
  resize,
  resizeWithKeyboard,
} = useColumnWidths({
  defaults: [36, 210, 140, 88, 96, 156, 126, 194],
  storageKey: 'turb_team_members_column_widths_v3',
  min: 36,
  max: 640,
});

function badgeClass(tone: BadgeTone): string {
  return `tm-badge--${tone}`;
}
</script>
<template>
  <MobileListTools :breakpoint="680" v-bind="selection" @change="emit('select-page', $event)">
    <div ref="mobileFilters" style="display: contents"></div>
  </MobileListTools>
  <div
    class="ui-table-wrap ui-table-scroll"
    tabindex="0"
    aria-label="成员表格，可横向滚动"
    :aria-busy="loading"
  >
    <table
      class="ui-table ui-table--sticky-end ui-table--cards"
      :style="{ '--ui-table-width': `${tableWidth}px` }"
    >
      <caption class="ui-sr-only">
        工作区已同步成员列表
      </caption>
      <colgroup>
        <col v-for="(width, idx) in widths" :key="idx" :style="{ width: `${width}px` }" />
      </colgroup>
      <TeamMembersFilters
        :filters="filters"
        :facets="facets"
        :visible="visible"
        :open-filter="openFilter"
        :selection="selection"
        :mobile-filters="mobileFilters"
        @select-page="emit('select-page', $event)"
        @linked="emit('linked', $event)"
        @role="emit('role', $event)"
        @membership="emit('membership', $event)"
        @filter="emit('filter', $event)"
        @resize="resize"
        @nudge="resizeWithKeyboard"
      />

      <tbody>
        <tr v-for="member in items" :key="member.id">
          <td class="ui-col-check">
            <input
              type="checkbox"
              :aria-label="`选择成员 ${member.email || member.remote_user_id || member.id}`"
              :checked="selectedIds.has(member.id)"
              :disabled="loading || !canChangeTeamMemberRole(member)"
              :title="
                canChangeTeamMemberRole(member) ? undefined : '仅已加入且具有远端用户标识的成员可调整角色'
              "
              @change="emit('select', member, ($event.target as HTMLInputElement).checked)"
            />
          </td>
          <td data-label="成员">
            <div class="tm-cell-stack">
              <div class="tm-cell-primary">
                <span :title="member.email || undefined">{{ member.email || '未返回' }}</span>
              </div>
              <div class="tm-cell-sub">
                {{ member.remote_user_id ? `远端 ID：${member.remote_user_id}` : '—' }}
              </div>
            </div>
          </td>

          <td data-label="本地账号">
            <div v-if="member.account" class="tm-cell-stack">
              <div class="tm-cell-primary">
                <button
                  type="button"
                  class="tm-link-btn tm-tabular"
                  @click="emit('account', member.account.id)"
                >
                  #{{ member.account.id }}
                </button>
                <span v-if="member.account.archived" class="tm-badge tm-badge--neutral">已归档</span>
              </div>
              <div v-if="member.account.email && member.account.email !== member.email" class="tm-cell-sub">
                {{ member.account.email }}
              </div>
            </div>
            <div v-else class="tm-cell-stack">
              <span class="tm-badge tm-badge--neutral">外部账号</span>
              <span class="tm-cell-sub">非本系统管理</span>
            </div>
          </td>

          <td data-label="角色">
            <span class="tm-badge" :class="badgeClass(teamRoleTone(member.role))">
              {{ teamRoleLabel(member.role) }}
            </span>
          </td>

          <td data-label="成员状态">
            <div class="tm-cell-stack">
              <div class="tm-cell-primary">
                <span class="tm-badge" :class="badgeClass(teamMembershipTone(member.membership_state))">
                  {{ teamMembershipLabel(member.membership_state) }}
                </span>
              </div>
              <div class="tm-cell-sub">
                {{ member.last_verified_at ? `核验 ${formatDateTime(member.last_verified_at)}` : '待核验' }}
              </div>
            </div>
          </td>

          <td data-label="加入时间">
            <span class="ui-time">
              {{ member.joined_at ? formatDateTime(member.joined_at) : '未返回' }}
            </span>
          </td>

          <td data-label="最近任务">
            <button
              v-if="member.latest_task?.task_id"
              type="button"
              class="tm-link-btn tm-tabular"
              @click="emit('task', member.latest_task!.task_id!, member.latest_task?.run_id)"
            >
              任务 #{{ member.latest_task?.task_id }}
            </button>
            <span v-else class="tm-cell-sub">—</span>
          </td>

          <td data-label="操作">
            <div class="tm-row-actions">
              <button
                type="button"
                class="tm-btn tm-btn--sm"
                :disabled="loading || !canChangeTeamMemberRole(member)"
                :title="
                  canChangeTeamMemberRole(member)
                    ? '调整此成员的工作区角色'
                    : '仅已加入且具有远端用户标识的成员可调整角色'
                "
                @click="emit('roles', [member])"
              >
                调整角色
              </button>
              <button
                type="button"
                class="tm-btn tm-btn--sm tm-btn--danger"
                :disabled="loading || Boolean(teamMemberLeaveReason(member, team?.manager_account.id))"
                :title="teamMemberLeaveReason(member, team?.manager_account.id) || '使用此成员账号退出工作区'"
                @click="emit('leave', [member])"
              >
                退出工作区
              </button>
              <button
                type="button"
                class="tm-btn tm-btn--sm tm-btn--danger"
                :disabled="
                  loading ||
                  Boolean(
                    teamMemberRemoveReason(
                      member,
                      team?.manager_account.id,
                      team?.role,
                      team?.manager_account.email,
                    ),
                  )
                "
                :title="
                  teamMemberRemoveReason(
                    member,
                    team?.manager_account.id,
                    team?.role,
                    team?.manager_account.email,
                  ) || '由管理母号移出此成员，已停用账号也可移出'
                "
                @click="emit('remove', [member])"
              >
                移出成员
              </button>
              <button
                v-if="member.account"
                type="button"
                class="tm-btn tm-btn--sm"
                @click="emit('account', member.account.id)"
              >
                查看本地账号
              </button>
              <button
                v-if="member.latest_task?.task_id"
                type="button"
                class="tm-btn tm-btn--sm"
                @click="emit('task', member.latest_task!.task_id!, member.latest_task?.run_id)"
              >
                查看任务
              </button>
              <span v-if="teamMemberLeaveReason(member, team?.manager_account.id)" class="tm-cell-sub">
                {{ teamMemberLeaveReason(member, team?.manager_account.id) }}
              </span>
            </div>
          </td>
        </tr>

        <TableState
          v-if="!items.length"
          :colspan="8"
          :loading="loading"
          :error="error"
          loading-title="正在加载工作区成员"
          loading-text="读取已同步的工作区成员与本地账号关联关系"
          error-title="加载工作区成员失败"
          :title="isFiltered ? '没有匹配的成员记录' : '暂无已同步成员'"
          :text="
            isFiltered ? '可调整搜索词或筛选条件后重新查询。' : '点击上方「同步」从工作区拉取最新成员名单。'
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
