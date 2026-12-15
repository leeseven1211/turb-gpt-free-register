<script setup lang="ts">
import { PopoverContent, PopoverPortal, PopoverRoot, PopoverTrigger } from 'reka-ui';
import type { TeamDTO, TeamDecimalId, TeamsHostCallbacks } from './contracts';
import {
  teamDisplayName,
  formatNullableCount,
  formatSeatLimitDisplay,
  teamRoleLabel,
  teamRoleTone,
  teamSyncLabel,
  teamSyncTone,
  teamAvailabilityLabel,
  teamAvailabilityTone,
  teamAvailabilityReason,
  teamSyncFailureReason,
  workspaceAvatarHue,
  workspaceInitials,
  type BadgeTone,
} from './statusLabels';

defineProps<{
  team: TeamDTO;
  selected: boolean;
  syncing: boolean;
  visible: boolean;
  openActionId: TeamDecimalId | null;
  deleteOpen: boolean;
  formatDateTime: TeamsHostCallbacks['formatDateTime'];
}>();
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
}>();

function badgeClass(tone: BadgeTone): string {
  return `tm-badge--${tone}`;
}
</script>
<template>
  <tr :class="{ 'is-selected': selected }">
    <td class="ui-col-check">
      <input
        type="checkbox"
        :aria-label="`选择工作区 ${teamDisplayName(team)}`"
        :checked="selected"
        @change="emit('select', team.id, ($event.target as HTMLInputElement).checked)"
      />
    </td>

    <td data-label="工作区">
      <div class="tm-workspace-identity">
        <div
          class="tm-workspace-avatar"
          :style="{ '--tm-hue': String(workspaceAvatarHue(team.workspace_id)) }"
          aria-hidden="true"
        >
          {{ workspaceInitials(teamDisplayName(team)) }}
        </div>
        <div class="tm-workspace-copy">
          <div class="tm-workspace-title-row">
            <button
              type="button"
              class="tm-workspace-name-btn"
              :title="teamDisplayName(team)"
              @click="emit('open-detail', team.id, 'members')"
            >
              {{ teamDisplayName(team) }}
            </button>
          </div>
          <div class="tm-workspace-sub">
            <span class="tm-mono" :title="team.workspace_id">{{ team.workspace_id }}</span>
          </div>
          <div class="tm-workspace-sub">
            <span class="tm-badge" :class="badgeClass(teamAvailabilityTone(team.availability?.status))">
              {{ teamAvailabilityLabel(team.availability?.status) }}
            </span>
          </div>
          <div
            v-if="team.last_sync_status === 'failed' || teamAvailabilityReason(team)"
            class="tm-cell-sub tm-availability-reason"
            :class="{ 'is-danger': team.last_sync_status === 'failed' }"
          >
            {{
              team.last_sync_status === 'failed' ? teamSyncFailureReason(team) : teamAvailabilityReason(team)
            }}
          </div>
          <button
            v-if="team.latest_sync_task?.task_id"
            type="button"
            class="tm-link-btn tm-tabular"
            :aria-label="`查看最近同步任务 #${team.latest_sync_task.task_id}`"
            @click="emit('task', team.latest_sync_task.task_id, team.latest_sync_task.run_id)"
          >
            同步任务 #{{ team.latest_sync_task.task_id }}
          </button>
        </div>
      </div>
    </td>

    <td data-label="管理母号">
      <div class="tm-cell-stack">
        <div class="tm-cell-primary">
          <button
            v-if="team.manager_account.id"
            type="button"
            class="tm-link-btn"
            :title="team.manager_account.email || undefined"
            @click="emit('account', team.manager_account.id)"
          >
            {{ team.manager_account.email || `#${team.manager_account.id}` }}
          </button>
          <span v-else>{{ team.manager_account.email || '—' }}</span>
        </div>
        <div class="tm-cell-sub" style="display: flex; align-items: center; gap: 5px; flex-wrap: wrap">
          <span class="tm-badge" :class="badgeClass(teamRoleTone(team.role))">
            {{ teamRoleLabel(team.role) }}
          </span>
          <span v-if="team.manager_account.archived" class="tm-badge tm-badge--neutral">已归档</span>
        </div>
      </div>
    </td>

    <td data-label="已确认成员">
      <div class="tm-metric-cell">
        <span class="tm-metric-val" :class="{ 'is-null': team.confirmed_member_count === null }">
          {{ formatNullableCount(team.confirmed_member_count, '待同步') }}
        </span>
      </div>
    </td>

    <td data-label="待接受邀请">
      <div class="tm-metric-cell">
        <span class="tm-metric-val" :class="{ 'is-null': team.pending_invite_count === null }">
          {{ formatNullableCount(team.pending_invite_count, '待同步') }}
        </span>
      </div>
    </td>

    <td data-label="处理中">
      <div class="tm-metric-cell">
        <span class="tm-metric-val" :class="{ 'is-processing': (team.processing_count ?? 0) > 0 }">
          {{ formatNullableCount(team.processing_count, '—') }}
        </span>
      </div>
    </td>

    <td data-label="席位 / 上限">
      <div class="tm-cell-stack">
        <div class="tm-cell-primary">
          <span>{{ formatSeatLimitDisplay(team).primary }}</span>
        </div>
        <div class="tm-cell-sub">
          <span class="tm-badge" :class="badgeClass(formatSeatLimitDisplay(team).tone)">
            {{ formatSeatLimitDisplay(team).secondary }}
          </span>
        </div>
      </div>
    </td>

    <td data-label="最近同步">
      <div class="tm-cell-stack">
        <div class="tm-cell-primary">
          <span class="tm-badge" :class="badgeClass(teamSyncTone(team.last_sync_status))">
            <span
              v-if="team.last_sync_status === 'queued' || team.last_sync_status === 'running'"
              class="tm-badge__dot"
            ></span>
            {{ teamSyncLabel(team.last_sync_status) }}
          </span>
        </div>
        <div class="tm-cell-sub tm-tabular">
          {{ team.last_synced_at ? formatDateTime(team.last_synced_at) : '暂无成功快照' }}
        </div>
      </div>
    </td>

    <td data-label="操作">
      <div class="tm-row-actions">
        <button type="button" class="tm-btn tm-btn--sm" @click="emit('open-detail', team.id, 'members')">
          查看
        </button>
        <button
          type="button"
          class="tm-btn tm-btn--sm tm-btn--soft"
          title="选择账号批量邀请并自动加入"
          @click="emit('open-join', team)"
        >
          拉人
        </button>
        <button
          type="button"
          class="tm-btn tm-btn--sm"
          :disabled="syncing || team.last_sync_status === 'queued' || team.last_sync_status === 'running'"
          @click="emit('sync', team)"
        >
          {{ syncing ? '同步中' : '同步' }}
        </button>
        <PopoverRoot
          :open="visible && openActionId === team.id"
          :modal="false"
          @update:open="emit('menu', $event ? team.id : null)"
        >
          <PopoverTrigger as-child
            ><button
              type="button"
              class="tm-inline-menu-trigger"
              :data-team-more="team.id"
              aria-label="更多操作"
            >
              ···
            </button></PopoverTrigger
          >
          <PopoverPortal>
            <PopoverContent
              class="tm-inline-menu__panel tm-list-menu__panel"
              :data-team-menu="team.id"
              side="bottom"
              align="end"
              :side-offset="5"
              :collision-padding="8"
              @close-auto-focus="
                (event) => {
                  if (deleteOpen) event.preventDefault();
                }
              "
            >
              <button type="button" @click="emit('tasks', team)">查看相关任务</button>
              <button type="button" @click="emit('edit', team)">设置别名与上限</button>
              <button type="button" @click="emit('change-manager', team)">更换管理母号</button>
              <button type="button" class="tm-menu-danger" @click="emit('delete', team)">删除工作区</button>
            </PopoverContent>
          </PopoverPortal>
        </PopoverRoot>
      </div>
    </td>
  </tr>
</template>
