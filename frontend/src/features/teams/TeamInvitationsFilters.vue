<script setup lang="ts">
import ColumnResizer from '../../components/ColumnResizer.vue';
import FilterPopover from '../../components/FilterPopover.vue';
import type { TeamInvitationFacets, TeamInvitationFilters } from '../../api/teams/invitationRead';
import type { TeamTableSelection } from './useTeamTableTools';
import {
  teamExecutionLabel,
  teamInvitationStateLabel,
  teamJoinStageLabel,
  teamMembershipLabel,
} from './statusLabels';
import {
  INVITATION_STATE_OPTIONS,
  MEMBERSHIP_STATE_OPTIONS,
  EXECUTION_STATUS_OPTIONS,
  STAGE_OPTIONS,
} from './teamInvitationFilters';

const props = defineProps<{
  filters: TeamInvitationFilters;
  facets: TeamInvitationFacets;
  visible: boolean;
  openFilter: string | null;
  selection: TeamTableSelection;
  mobileFilters: HTMLElement | null;
}>();
const emit = defineEmits<{
  'select-page': [checked: boolean];
  filter: [value: string | null];
  business: [field: 'invitationState' | 'membershipState', value: string];
  execution: [field: 'executionStatus' | 'stage', value: string];
  'clear-business': [];
  'clear-execution': [];
  resize: [index: number, event: PointerEvent];
  nudge: [index: number, delta: number];
}>();
function facetCount(field: keyof TeamInvitationFacets, value: string): number | null {
  const list = props.facets[field];
  if (!list) return null;
  const hit = list.find((item) => item.value === value);
  return hit ? hit.count : null;
}
</script>
<template>
  <thead>
    <tr>
      <th scope="col">
        <span style="display: inline-flex; align-items: center; gap: 10px">
          <input
            v-if="!mobileFilters"
            type="checkbox"
            :aria-label="selection.label"
            :checked="selection.checked"
            :indeterminate="selection.indeterminate"
            :disabled="selection.disabled"
            @change="emit('select-page', ($event.target as HTMLInputElement).checked)"
          />
          <span>目标账号</span>
        </span>
        <ColumnResizer
          label="目标账号"
          @start="emit('resize', 0, $event)"
          @nudge="emit('nudge', 0, $event)"
        />
      </th>

      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="业务事实"
            :active="Boolean(filters.invitationState || filters.membershipState)"
            :summary="
              [
                filters.invitationState ? teamInvitationStateLabel(filters.invitationState) : '',
                filters.membershipState ? teamMembershipLabel(filters.membershipState) : '',
              ]
                .filter(Boolean)
                .join(' · ')
            "
            :open="visible && openFilter === 'business'"
            @update:open="emit('filter', $event ? 'business' : null)"
          >
            <div style="display: grid; gap: 10px">
              <label class="tm-field">
                <span class="tm-field__label">邀请状态</span>
                <select
                  :value="filters.invitationState"
                  aria-label="筛选邀请状态"
                  @change="emit('business', 'invitationState', ($event.target as HTMLSelectElement).value)"
                >
                  <option value="">全部邀请状态</option>
                  <option v-for="opt in INVITATION_STATE_OPTIONS" :key="opt.value" :value="opt.value">
                    {{ opt.label
                    }}{{
                      facetCount('invitationState', opt.value) !== null
                        ? ` (${facetCount('invitationState', opt.value)})`
                        : ''
                    }}
                  </option>
                </select>
              </label>

              <label class="tm-field">
                <span class="tm-field__label">成员状态</span>
                <select
                  :value="filters.membershipState"
                  aria-label="筛选成员状态"
                  @change="emit('business', 'membershipState', ($event.target as HTMLSelectElement).value)"
                >
                  <option value="">全部成员状态</option>
                  <option v-for="opt in MEMBERSHIP_STATE_OPTIONS" :key="opt.value" :value="opt.value">
                    {{ opt.label
                    }}{{
                      facetCount('membershipState', opt.value) !== null
                        ? ` (${facetCount('membershipState', opt.value)})`
                        : ''
                    }}
                  </option>
                </select>
              </label>

              <div class="list-filter-actions">
                <button type="button" @click="emit('clear-business')">清除</button>
                <button type="button" class="list-filter-primary" @click="emit('filter', null)">完成</button>
              </div>
            </div>
          </FilterPopover>
        </Teleport>
        <ColumnResizer
          label="业务事实"
          @start="emit('resize', 1, $event)"
          @nudge="emit('nudge', 1, $event)"
        />
      </th>

      <th scope="col">
        <Teleport :to="mobileFilters" :disabled="!mobileFilters">
          <FilterPopover
            label="执行与阶段"
            :active="Boolean(filters.executionStatus || filters.stage)"
            :summary="
              [
                filters.executionStatus ? teamExecutionLabel(filters.executionStatus) : '',
                filters.stage ? teamJoinStageLabel(filters.stage) : '',
              ]
                .filter(Boolean)
                .join(' · ')
            "
            :open="visible && openFilter === 'execution'"
            @update:open="emit('filter', $event ? 'execution' : null)"
          >
            <div style="display: grid; gap: 10px">
              <label class="tm-field">
                <span class="tm-field__label">执行状态</span>
                <select
                  :value="filters.executionStatus"
                  aria-label="筛选执行状态"
                  @change="emit('execution', 'executionStatus', ($event.target as HTMLSelectElement).value)"
                >
                  <option value="">全部执行状态</option>
                  <option v-for="opt in EXECUTION_STATUS_OPTIONS" :key="opt.value" :value="opt.value">
                    {{ opt.label
                    }}{{
                      facetCount('executionStatus', opt.value) !== null
                        ? ` (${facetCount('executionStatus', opt.value)})`
                        : ''
                    }}
                  </option>
                </select>
              </label>

              <label class="tm-field">
                <span class="tm-field__label">当前阶段</span>
                <select
                  :value="filters.stage"
                  aria-label="筛选当前阶段"
                  @change="emit('execution', 'stage', ($event.target as HTMLSelectElement).value)"
                >
                  <option value="">全部阶段</option>
                  <option v-for="opt in STAGE_OPTIONS" :key="opt.value" :value="opt.value">
                    {{ opt.label
                    }}{{
                      facetCount('stage', opt.value) !== null ? ` (${facetCount('stage', opt.value)})` : ''
                    }}
                  </option>
                </select>
              </label>

              <div class="list-filter-actions">
                <button type="button" @click="emit('clear-execution')">清除</button>
                <button type="button" class="list-filter-primary" @click="emit('filter', null)">完成</button>
              </div>
            </div>
          </FilterPopover>
        </Teleport>
        <ColumnResizer
          label="执行与阶段"
          @start="emit('resize', 2, $event)"
          @nudge="emit('nudge', 2, $event)"
        />
      </th>

      <th scope="col">
        结果摘要
        <ColumnResizer
          label="结果摘要"
          @start="emit('resize', 3, $event)"
          @nudge="emit('nudge', 3, $event)"
        />
      </th>

      <th scope="col">
        时间
        <ColumnResizer label="时间" @start="emit('resize', 4, $event)" @nudge="emit('nudge', 4, $event)" />
      </th>

      <th scope="col">操作</th>
    </tr>
  </thead>
</template>
