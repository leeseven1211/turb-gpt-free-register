<script setup lang="ts">
import type { TeamDTO, TeamDetailResponse, TeamsHostCallbacks } from './contracts';
import { teamExecutionLabel, teamExecutionTone, teamSyncFailureReason, type BadgeTone } from './statusLabels';
import type { TeamDetailTrackedTask } from './useTeamDetailTasks';

defineProps<{
  placement: 'summary' | 'tasks';
  team: TeamDTO | null;
  error: string;
  actions: TeamDetailResponse['actions'] | null;
  callbacks: TeamsHostCallbacks;
  syncDisabled: boolean;
  reverifying: boolean;
  showPermissionBanner: boolean;
  permissionBannerMessage: string;
  trackedTasks: TeamDetailTrackedTask[];
}>();

const emit = defineEmits<{
  retry: [];
  sync: [];
  reverify: [];
  'open-change-manager': [];
}>();

function badgeClass(tone: BadgeTone): string {
  return `tm-badge--${tone}`;
}
</script>

<template>
  <template v-if="placement === 'summary'">
    <!-- 加载失败整页兜底 -->
    <div v-if="error && !team" class="tm-banner tm-banner--danger" role="alert">
      <div class="tm-banner__copy">
        <strong>加载工作区详情失败：</strong>
        <span>{{ error }}</span>
      </div>
      <div class="tm-row-actions">
        <button type="button" class="tm-btn tm-btn--sm" @click="emit('retry')">重试</button>
      </div>
    </div>

    <!-- 同步失败但保留上次成功快照横幅 -->
    <div v-if="team && team.last_sync_status === 'failed'" class="tm-banner tm-banner--warning" role="alert">
      <div class="tm-banner__copy">
        <strong>最近一次同步失败：</strong>
        <span>{{ teamSyncFailureReason(team) }}</span>
        <span v-if="team.last_synced_at">
          以下展示历史成员快照（{{ callbacks.formatDateTime(team.last_synced_at) }}）。
        </span>
        <span v-else>暂无成功同步的成员快照。</span>
      </div>
      <div class="tm-row-actions">
        <button
          v-if="team.latest_sync_task?.task_id"
          type="button"
          class="tm-btn tm-btn--sm"
          :aria-label="`查看最近同步任务 #${team.latest_sync_task.task_id}`"
          @click="callbacks.openTask(team.latest_sync_task.task_id, team.latest_sync_task.run_id)"
        >
          查看同步任务 #{{ team.latest_sync_task.task_id }}
        </button>
        <button type="button" class="tm-btn tm-btn--sm" :disabled="syncDisabled" @click="emit('sync')">
          立即重新同步
        </button>
      </div>
    </div>

    <!-- 权限或登录态失效横幅 -->
    <div v-if="team && showPermissionBanner" class="tm-banner tm-banner--danger" role="alert">
      <div class="tm-banner__copy">
        <strong>管理权限异常：</strong>
        <span>{{ permissionBannerMessage }}</span>
      </div>
      <div class="tm-row-actions">
        <button
          type="button"
          class="tm-btn tm-btn--sm"
          :disabled="reverifying || (actions ? !actions.reverify.enabled : false)"
          @click="emit('reverify')"
        >
          {{ reverifying ? '核验提交中…' : '重新核验权限' }}
        </button>
        <button type="button" class="tm-btn tm-btn--sm tm-btn--danger" @click="emit('open-change-manager')">
          更换管理母号
        </button>
      </div>
    </div>
  </template>
  <template v-else>
    <div
      v-if="trackedTasks.length"
      class="tm-banner tm-banner--info"
      aria-label="本页提交的工作区任务"
      aria-live="polite"
    >
      <div class="tm-banner__copy">
        <div
          v-for="tracked in trackedTasks"
          :key="`${tracked.receipt.task_id}:${tracked.receipt.run_id}`"
          class="tm-row-actions"
        >
          <span>{{ tracked.label }}</span>
          <span class="tm-badge" :class="badgeClass(teamExecutionTone(tracked.status))">{{
            teamExecutionLabel(tracked.status)
          }}</span>
          <button
            type="button"
            class="tm-link-btn"
            @click="callbacks.openTask(tracked.receipt.task_id, tracked.receipt.run_id)"
          >
            查看任务 #{{ tracked.receipt.task_id }} 及逐项结果
          </button>
          <span v-if="tracked.progressError" class="tm-cell-sub"
            >任务进度暂不可读取，{{ tracked.progressError }}</span
          >
        </div>
      </div>
    </div>
  </template>
</template>
