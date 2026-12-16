<script setup lang="ts">
import ColumnResizer from '../../components/ColumnResizer.vue';
import FilterPopover from '../../components/FilterPopover.vue';
import type { TeamWorkspaceFacets, TeamWorkspaceFilters } from '../../api/teams/workspaceQueries';
import type { TeamTableSelection } from './useTeamTableTools';
import { teamRoleLabel, teamSyncLabel } from './statusLabels';

const props = defineProps<{
  filters: Pick<TeamWorkspaceFilters, 'role' | 'lastSyncStatus'>;
  facets: TeamWorkspaceFacets;
  visible: boolean;
  openFilter: string | null;
  selection: TeamTableSelection;
  mobileFilters: HTMLElement | null;
}>();
const emit = defineEmits<{
  'select-page': [checked: boolean];
  role: [value: string];
  'sync-status': [value: string];
  filter: [value: string | null];
  resize: [index: number, event: PointerEvent];
  nudge: [index: number, delta: number];
}>();
const ROLE_OPTIONS = [
  { value: 'owner', label: '所有者' },
  { value: 'admin', label: '管理员' },
  { value: 'member', label: '成员' },
  { value: 'unknown', label: '待核验' },
] as const;

const SYNC_STATUS_OPTIONS = [
  { value: 'never', label: '未同步' },
  { value: 'queued', label: '排队同步' },
  { value: 'running', label: '同步中' },
  { value: 'success', label: '已同步' },
  { value: 'failed', label: '同步失败' },
  { value: 'partial_success', label: '部分同步' },
  { value: 'interrupted', label: '同步中断' },
] as const;

function facetCount(field: keyof TeamWorkspaceFacets, value: string): number | null {
  const list = props.facets[field];
  if (!list) return null;
  const hit = list.find((item) => item.value === value);
  return hit ? hit.count : null;
}
</script>
<template>
  <thead>
    <tr>
      <th scope="col" class="ui-col-check">
        <input
          v-if="!mobileFilters"
          type="checkbox"
          :aria-label="selection.label"
          :checked="selection.checked"
          :indeterminate="selection.indeterminate"
          :disabled="selection.disabled"
          @change="emit('select-page', ($event.target as HTMLInputElement).checked)"
        />
      </th>

      <th scope="col">
        工作区
        <ColumnResizer label="工作区" @start="emit('resize', 1, $event)" @nudge="emit('nudge', 1, $event)" />
      </th>

      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="管理母号"
            :active="Boolean(filters.role)"
            :summary="filters.role ? teamRoleLabel(filters.role) : ''"
            :open="visible && openFilter === 'role'"
            @update:open="emit('filter', $event ? 'role' : null)"
          >
            <fieldset class="list-filter-options">
              <legend class="ui-sr-only">按母号角色筛选</legend>
              <label class="list-filter-option">
                <input
                  type="radio"
                  name="team-role"
                  value=""
                  :checked="!filters.role"
                  @change="emit('role', '')"
                />
                <span>全部角色</span>
              </label>
              <label v-for="opt in ROLE_OPTIONS" :key="opt.value" class="list-filter-option">
                <input
                  type="radio"
                  name="team-role"
                  :value="opt.value"
                  :checked="filters.role === opt.value"
                  @change="emit('role', opt.value)"
                />
                <span>{{ opt.label }}</span>
                <small v-if="facetCount('role', opt.value) !== null">{{
                  facetCount('role', opt.value)
                }}</small>
              </label>
            </fieldset>
            <div class="list-filter-actions">
              <button type="button" @click="emit('role', '')">清除</button>
              <button type="button" class="list-filter-primary" @click="emit('filter', null)">完成</button>
            </div>
          </FilterPopover>
        </Teleport>
        <ColumnResizer
          label="管理母号"
          @start="emit('resize', 2, $event)"
          @nudge="emit('nudge', 2, $event)"
        />
      </th>

      <th scope="col" title="远端已确认加入的成员数">
        已确认
        <ColumnResizer
          label="已确认成员"
          @start="emit('resize', 3, $event)"
          @nudge="emit('nudge', 3, $event)"
        />
      </th>

      <th scope="col" title="远端待接受的邀请数">
        待接受
        <ColumnResizer
          label="待接受邀请"
          @start="emit('resize', 4, $event)"
          @nudge="emit('nudge', 4, $event)"
        />
      </th>

      <th scope="col">
        处理中
        <ColumnResizer label="处理中" @start="emit('resize', 5, $event)" @nudge="emit('nudge', 5, $event)" />
      </th>

      <th scope="col">
        席位 / 上限
        <ColumnResizer
          label="席位 / 上限"
          @start="emit('resize', 6, $event)"
          @nudge="emit('nudge', 6, $event)"
        />
      </th>

      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="最近同步"
            :active="Boolean(filters.lastSyncStatus)"
            :summary="filters.lastSyncStatus ? teamSyncLabel(filters.lastSyncStatus) : ''"
            :open="visible && openFilter === 'lastSyncStatus'"
            @update:open="emit('filter', $event ? 'lastSyncStatus' : null)"
          >
            <fieldset class="list-filter-options">
              <legend class="ui-sr-only">按同步状态筛选</legend>
              <label class="list-filter-option">
                <input
                  type="radio"
                  name="team-sync"
                  value=""
                  :checked="!filters.lastSyncStatus"
                  @change="emit('sync-status', '')"
                />
                <span>全部同步状态</span>
              </label>
              <label v-for="opt in SYNC_STATUS_OPTIONS" :key="opt.value" class="list-filter-option">
                <input
                  type="radio"
                  name="team-sync"
                  :value="opt.value"
                  :checked="filters.lastSyncStatus === opt.value"
                  @change="emit('sync-status', opt.value)"
                />
                <span>{{ opt.label }}</span>
                <small v-if="facetCount('lastSyncStatus', opt.value) !== null">
                  {{ facetCount('lastSyncStatus', opt.value) }}
                </small>
              </label>
            </fieldset>
            <div class="list-filter-actions">
              <button type="button" @click="emit('sync-status', '')">清除</button>
              <button type="button" class="list-filter-primary" @click="emit('filter', null)">完成</button>
            </div>
          </FilterPopover>
        </Teleport>
        <ColumnResizer
          label="最近同步"
          @start="emit('resize', 7, $event)"
          @nudge="emit('nudge', 7, $event)"
        />
      </th>

      <th scope="col">操作</th>
    </tr>
  </thead>
</template>
