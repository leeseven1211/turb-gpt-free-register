<script setup lang="ts">
import { computed } from 'vue';
import { optionalTaskId, taskId, type TaskId } from '../../../api/taskIds';
import { shortErrorLabel } from '../../../shared/errorLabels';
import { formatDuration, label, statusTone } from '../presentation';
import { object, progressLabel, text, type Progress } from './model';

type ChildTask = NonNullable<NonNullable<Progress['outcome']>['child_tasks']>[number];
type ChildTaskReference = Omit<ChildTask, 'task_id'> & { task_id?: TaskId | null };
type DisplayChildTask = ChildTaskReference & { task_id: TaskId | null; run_id: TaskId | null };

const props = defineProps<{
  children: ChildTaskReference[];
  parentStatus?: string | null;
  waitLabel?: string | null;
}>();
const emit = defineEmits<{ child: [taskId: TaskId, runId: TaskId | null] }>();

const rows = computed<DisplayChildTask[]>(() =>
  props.children.map((child) => {
    let childTaskId: TaskId | null = null;
    try {
      if (child.task_id != null && child.task_id !== '') childTaskId = taskId(child.task_id);
    } catch {
      /* 保留缺失或无效引用，避免从列表中隐藏后端占位记录。 */
    }
    let childRunId: TaskId | null = null;
    try {
      childRunId = optionalTaskId(child.run_id);
    } catch {
      /* 无效运行引用按不可用记录展示。 */
    }
    return { ...child, task_id: childTaskId, run_id: childRunId };
  }),
);
const parentStatus = computed(() => text(props.parentStatus).toLowerCase());
const isParentTerminal = computed(() =>
  [
    'success',
    'partial_success',
    'failed',
    'stopped',
    'cancelled',
    'interrupted',
    'deactivated',
    'unsupported',
    'attention_required',
    'request_unknown',
    'manual_reconcile',
    'password_confirmation_pending',
  ].includes(parentStatus.value),
);
const waitingLabel = computed(() => {
  const waitingChild = rows.value.find((child) =>
    ['waiting', 'queued', 'pending'].includes(text(child.status).toLowerCase()),
  );
  const stage = text(waitingChild?.current_stage).toLowerCase();
  if (waitingChild?.task_type === 'team_member_roles') return '等待成员角色调整';
  if (waitingChild?.task_type === 'team_member_leave') return '等待成员退出';
  if (waitingChild?.task_type === 'team_member_remove') return '等待成员移出';
  if (waitingChild?.task_type === 'team_invite' || stage === 'invite') return '等待发送邀请';
  if (
    waitingChild?.task_type === 'team_accept' ||
    ['member_auth', 'accept', 'member_verify', 'persist'].includes(stage)
  )
    return '等待成员核验';
  return '等待子任务';
});
const parentStatusLabel = computed(() => {
  if (isParentTerminal.value) return progressLabel(parentStatus.value);
  if (props.waitLabel) return props.waitLabel;
  if (
    ['waiting', 'queued', 'pending', 'running'].includes(parentStatus.value) &&
    rows.value.some((child) => ['waiting', 'queued', 'pending'].includes(text(child.status).toLowerCase()))
  )
    return waitingLabel.value;
  if (parentStatus.value === 'running' || parentStatus.value === 'queued' || parentStatus.value === 'pending')
    return '执行中';
  return progressLabel(parentStatus.value);
});
const parentStatusText = computed(() => progressLabel(parentStatus.value));

function childName(child: DisplayChildTask): string {
  const memberLabel = text(child.label).trim();
  if (memberLabel) return memberLabel;
  return child.task_type === 'team_invite'
    ? '发送邀请'
    : child.task_type === 'team_accept'
      ? '成员认证、接受邀请与保存'
      : label('task_type', child.task_type);
}
function childStage(child: DisplayChildTask): string {
  const stage = text(child.current_stage_label).trim();
  if (stage) return stage;
  const key = text(child.current_stage).trim();
  return key ? label('stage', key) : '—';
}
function childDuration(child: DisplayChildTask): string {
  if (child.duration_ms != null && Number.isFinite(Number(child.duration_ms)))
    return formatDuration(child.duration_ms);
  const start = Date.parse(text(child.started_at));
  const end = Date.parse(text(child.completed_at));
  return Number.isFinite(start) && Number.isFinite(end) && end >= start ? formatDuration(end - start) : '—';
}
function childFailure(child: DisplayChildTask): string {
  const info = object(child.error_info);
  const short = Object.keys(info).length ? shortErrorLabel(info) : '';
  const message = text(child.error_message).trim();
  return short && short !== '原因未分类' ? [short, message].filter(Boolean).join(' · ') : message;
}
function childAvailable(child: DisplayChildTask): boolean {
  return child.available !== false && child.task_id != null && child.run_id != null;
}
function childStatusLabel(child: DisplayChildTask): string {
  return childAvailable(child) ? progressLabel(child.status) : '记录不可用';
}
function showChild(child: DisplayChildTask) {
  if (child.available === false || child.task_id == null || child.run_id == null) return;
  emit('child', child.task_id, child.run_id);
}
</script>

<template>
  <div class="tc-team-child-tasks" aria-label="Team 子任务执行列表">
    <div class="tc-team-child-tasks__heading">
      <div>
        子任务明细 · <strong>{{ parentStatusLabel }}</strong>
      </div>
      <small>整体状态：{{ parentStatusText }}</small>
    </div>
    <p v-if="!rows.length && !isParentTerminal" class="tc-detail-muted">等待子任务创建</p>
    <p v-else-if="!rows.length && parentStatus === 'success'" class="tc-detail-muted">本次无独立子任务</p>
    <p v-else-if="!rows.length" class="tc-detail-muted">本次未创建独立子任务</p>
    <ul v-else class="tc-team-child-task-list">
      <li
        v-for="(child, index) in rows"
        :key="`${String(child.task_type || 'child')}:${String(child.task_id ?? 'missing-task')}:${String(child.run_id ?? 'missing-run')}:${index}`"
        :class="[
          'tc-team-child-task',
          `tc-team-child-task--${childAvailable(child) ? statusTone(child.status) : 'neutral'}`,
        ]"
      >
        <div class="tc-team-child-task__main">
          <strong>{{ childName(child) }}</strong>
          <span class="tc-team-child-task__id"
            >{{ child.task_id != null ? `任务 #${child.task_id}` : '任务编号缺失'
            }}<template v-if="child.run_id != null"> · 运行 #{{ child.run_id }}</template
            ><template v-else> · 运行编号缺失</template></span
          >
        </div>
        <span
          :class="[
            'tc-team-child-task__status',
            `tc-team-child-task__status--${childAvailable(child) ? statusTone(child.status) : 'neutral'}`,
          ]"
          >{{ childStatusLabel(child) }}</span
        >
        <dl class="tc-team-child-task__facts">
          <div>
            <dt>当前阶段</dt>
            <dd>{{ childStage(child) }}</dd>
          </div>
          <div>
            <dt>耗时</dt>
            <dd>{{ childDuration(child) }}</dd>
          </div>
          <div v-if="childFailure(child)">
            <dt>失败原因</dt>
            <dd>{{ childFailure(child) }}</dd>
          </div>
        </dl>
        <button
          type="button"
          :disabled="!childAvailable(child)"
          :title="childAvailable(child) ? '查看详情' : '子任务记录不可用'"
          :aria-label="childAvailable(child) ? `查看${childName(child)}详情` : '子任务记录不可用'"
          @click="showChild(child)"
        >
          查看详情
        </button>
        <small v-if="!childAvailable(child)" class="tc-team-child-task__unavailable">子任务记录不可用</small>
      </li>
    </ul>
  </div>
</template>
