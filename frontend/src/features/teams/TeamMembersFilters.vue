<script setup lang="ts">
import ColumnResizer from '../../components/ColumnResizer.vue';
import FilterPopover from '../../components/FilterPopover.vue';
import type { TeamFacets } from './contracts';
import type { TeamTableSelection } from './useTeamTableTools';
import { teamRoleLabel } from './statusLabels';
import {
  ROLE_OPTIONS,
  MEMBERSHIP_STATE_OPTIONS,
  LINKED_OPTIONS,
  type TeamMemberFilters,
} from './teamMemberFilters';

const props = defineProps<{
  filters: TeamMemberFilters;
  facets: TeamFacets;
  visible: boolean;
  openFilter: string | null;
  selection: TeamTableSelection;
  mobileFilters: HTMLElement | null;
}>();
const emit = defineEmits<{
  'select-page': [checked: boolean];
  linked: [value: 'all' | 'linked' | 'unlinked'];
  role: [value: string];
  membership: [value: string];
  filter: [value: string | null];
  resize: [index: number, event: PointerEvent];
  nudge: [index: number, delta: number];
}>();
function facetCount(field: string, value: string): number | null {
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
        成员
        <ColumnResizer label="成员" @start="emit('resize', 1, $event)" @nudge="emit('nudge', 1, $event)" />
      </th>
      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="本地账号"
            :active="filters.linked !== 'all'"
            :summary="LINKED_OPTIONS.find((o) => o.value === filters.linked)?.label"
            :open="visible && openFilter === 'linked'"
            @update:open="emit('filter', $event ? 'linked' : null)"
          >
            <fieldset class="list-filter-options">
              <legend class="ui-sr-only">本地账号关联筛选</legend>
              <label v-for="opt in LINKED_OPTIONS" :key="opt.value" class="list-filter-option">
                <input
                  type="radio"
                  name="member-linked"
                  :value="opt.value"
                  :checked="filters.linked === opt.value"
                  @change="emit('linked', opt.value)"
                />
                <span>{{ opt.label }}</span>
                <small v-if="facetCount('linked', opt.value) !== null">{{
                  facetCount('linked', opt.value)
                }}</small>
              </label>
            </fieldset>
            <div class="list-filter-actions">
              <button type="button" @click="emit('linked', 'all')">重置</button>
              <button type="button" class="list-filter-primary" @click="emit('filter', null)">完成</button>
            </div>
          </FilterPopover>
        </Teleport>
        <ColumnResizer
          label="本地账号"
          @start="emit('resize', 2, $event)"
          @nudge="emit('nudge', 2, $event)"
        />
      </th>
      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="角色"
            :active="Boolean(filters.role)"
            :summary="filters.role ? teamRoleLabel(filters.role) : ''"
            :open="visible && openFilter === 'role'"
            @update:open="emit('filter', $event ? 'role' : null)"
          >
            <fieldset class="list-filter-options">
              <legend class="ui-sr-only">成员角色筛选</legend>
              <label class="list-filter-option">
                <input
                  type="radio"
                  name="member-role"
                  value=""
                  :checked="!filters.role"
                  @change="emit('role', '')"
                />
                <span>全部角色</span>
              </label>
              <label v-for="opt in ROLE_OPTIONS" :key="opt.value" class="list-filter-option">
                <input
                  type="radio"
                  name="member-role"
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
        <ColumnResizer label="角色" @start="emit('resize', 3, $event)" @nudge="emit('nudge', 3, $event)" />
      </th>
      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="成员状态"
            :active="filters.membershipState !== 'joined'"
            :summary="MEMBERSHIP_STATE_OPTIONS.find((o) => o.value === filters.membershipState)?.label"
            :open="visible && openFilter === 'membershipState'"
            @update:open="emit('filter', $event ? 'membershipState' : null)"
          >
            <fieldset class="list-filter-options">
              <legend class="ui-sr-only">成员状态筛选</legend>
              <label v-for="opt in MEMBERSHIP_STATE_OPTIONS" :key="opt.value" class="list-filter-option">
                <input
                  type="radio"
                  name="member-state"
                  :value="opt.value"
                  :checked="filters.membershipState === opt.value"
                  @change="emit('membership', opt.value)"
                />
                <span>{{ opt.label }}</span>
                <small v-if="facetCount('membershipState', opt.value) !== null">{{
                  facetCount('membershipState', opt.value)
                }}</small>
              </label>
            </fieldset>
            <div class="list-filter-actions">
              <button type="button" @click="emit('membership', 'joined')">恢复已加入</button>
              <button type="button" class="list-filter-primary" @click="emit('filter', null)">完成</button>
            </div>
          </FilterPopover>
        </Teleport>
        <ColumnResizer
          label="成员状态"
          @start="emit('resize', 4, $event)"
          @nudge="emit('nudge', 4, $event)"
        />
      </th>
      <th scope="col">
        加入时间
        <ColumnResizer
          label="加入时间"
          @start="emit('resize', 5, $event)"
          @nudge="emit('nudge', 5, $event)"
        />
      </th>
      <th scope="col">
        最近任务
        <ColumnResizer
          label="最近任务"
          @start="emit('resize', 6, $event)"
          @nudge="emit('nudge', 6, $event)"
        />
      </th>
      <th scope="col">操作</th>
    </tr>
  </thead>
</template>
