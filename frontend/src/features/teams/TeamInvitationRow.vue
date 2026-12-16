<script setup lang="ts">
import ListResult from '../../components/ListResult.vue';
import type { TeamDecimalId, TeamInvitationDTO, TeamsHostCallbacks } from './contracts';
import {
  formatInvitationBusinessFacts,
  formatInvitationExecutionFacts,
  formatInvitationResultSummary,
  isInviteOnlyInvitation,
  TEAM_ACTIVE_EXECUTION_STATUSES,
  type BadgeTone,
} from './statusLabels';

defineProps<{
  row: TeamInvitationDTO;
  selected: boolean;
  acting: boolean;
  formatDateTime: TeamsHostCallbacks['formatDateTime'];
}>();
const emit = defineEmits<{
  select: [row: TeamInvitationDTO, checked: boolean];
  continue: [row: TeamInvitationDTO];
  retry: [row: TeamInvitationDTO];
  task: [taskId: TeamDecimalId, runId?: TeamDecimalId | null];
  account: [accountId: TeamDecimalId];
}>();
function badgeClass(tone: BadgeTone): string {
  return `tm-badge--${tone}`;
}
</script>
<template>
  <tr :class="{ 'is-selected': selected }">
    <!-- 第 1 列：目标账号 -->
    <td data-label="目标账号">
      <div style="display: flex; align-items: flex-start; gap: 10px; min-width: 0">
        <input
          type="checkbox"
          style="margin-top: 3px"
          :aria-label="`选择邀请记录 ${row.email_snapshot}`"
          :checked="selected"
          @change="emit('select', row, ($event.target as HTMLInputElement).checked)"
        />
        <div class="tm-cell-stack">
          <div class="tm-cell-primary">
            <span :title="row.email_snapshot || undefined">{{
              row.email_snapshot || row.account?.email || '未返回'
            }}</span>
          </div>
          <div class="tm-cell-sub" style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap">
            <button
              v-if="row.account?.id"
              type="button"
              class="tm-link-btn tm-tabular"
              @click="emit('account', row.account!.id)"
            >
              #{{ row.account?.id }}
            </button>
            <template v-else>
              <span class="tm-badge tm-badge--neutral">外部账号</span>
              <span>非本系统管理</span>
            </template>
            <span v-if="row.account?.archived" class="tm-badge tm-badge--neutral">已归档</span>
          </div>
        </div>
      </div>
    </td>

    <!-- 第 2 列：业务事实 -->
    <td data-label="业务事实">
      <div class="tm-cell-stack">
        <div class="tm-cell-primary">
          <span class="tm-badge" :class="badgeClass(formatInvitationBusinessFacts(row).tone)">
            {{ formatInvitationBusinessFacts(row).primary }}
          </span>
        </div>
        <div class="tm-cell-sub">
          {{ formatInvitationBusinessFacts(row).secondary }}
        </div>
      </div>
    </td>

    <!-- 第 3 列：执行与阶段 -->
    <td data-label="执行与阶段">
      <div class="tm-cell-stack">
        <div class="tm-cell-primary">
          <span class="tm-badge" :class="badgeClass(formatInvitationExecutionFacts(row).tone)">
            <span
              v-if="TEAM_ACTIVE_EXECUTION_STATUSES.has(row.latest_execution.status)"
              class="tm-badge__dot"
            ></span>
            {{ formatInvitationExecutionFacts(row).primary }}
          </span>
        </div>
        <div class="tm-cell-sub" :title="formatInvitationExecutionFacts(row).secondary">
          {{ formatInvitationExecutionFacts(row).secondary }}
        </div>
      </div>
    </td>

    <!-- 第 4 列：结果摘要 -->
    <td data-label="结果摘要">
      <ListResult
        :label="formatInvitationResultSummary(row).label"
        :secondary="formatInvitationResultSummary(row).secondary"
        :tone="formatInvitationResultSummary(row).tone"
        :title="formatInvitationResultSummary(row).detail || formatInvitationResultSummary(row).label"
      >
        <template v-if="formatInvitationResultSummary(row).detail" #details>
          <p v-if="row.latest_execution.error_info?.code">
            原因码：<span class="tm-mono">{{ row.latest_execution.error_info?.code }}</span>
          </p>
          <p>{{ formatInvitationResultSummary(row).detail }}</p>
        </template>
      </ListResult>
    </td>

    <!-- 第 5 列：时间 -->
    <td data-label="时间">
      <div class="tm-cell-stack">
        <div class="tm-cell-sub">
          核验于：{{ row.last_verified_at ? formatDateTime(row.last_verified_at) : '—' }}
        </div>
        <div class="tm-cell-sub">更新于：{{ formatDateTime(row.updated_at) }}</div>
      </div>
    </td>

    <!-- 第 6 列：操作 -->
    <td data-label="操作">
      <div class="tm-row-actions">
        <button
          v-if="row.actions.continue.enabled && !isInviteOnlyInvitation(row)"
          type="button"
          class="tm-btn tm-btn--sm tm-btn--soft"
          :disabled="acting"
          @click="emit('continue', row)"
        >
          继续加入
        </button>
        <button
          v-if="row.actions.retry.enabled"
          type="button"
          class="tm-btn tm-btn--sm"
          :disabled="acting"
          @click="emit('retry', row)"
        >
          {{ isInviteOnlyInvitation(row) ? '重试发送' : '重跑' }}
        </button>
        <button
          v-if="row.actions.view_task.enabled && row.latest_execution.task_id"
          type="button"
          class="tm-btn tm-btn--sm tm-btn--ghost"
          @click="emit('task', row.latest_execution.task_id, row.latest_execution.run_id)"
        >
          查看任务
        </button>
        <span
          v-if="
            (!row.actions.continue.enabled || isInviteOnlyInvitation(row)) &&
            !row.actions.retry.enabled &&
            !(row.actions.view_task.enabled && row.latest_execution.task_id)
          "
          class="tm-cell-sub"
        >
          —
        </span>
      </div>
    </td>
  </tr>
</template>
