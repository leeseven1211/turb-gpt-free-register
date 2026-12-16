import type { OperationTask } from '../../api/tasks';
import { failureStageText, formatDuration, label, record } from './presentation';

export const taskTableColumns = [
  '选择',
  'ID',
  '类型',
  '目标',
  '执行状态',
  '目标状态',
  '批次 / 触发',
  '运行次数',
  '当前步骤',
  '创建 / 完成',
  '结果 / 错误',
  '操作',
];

export const taskTableColumnDefaults = [40, 72, 148, 198, 108, 112, 145, 88, 160, 176, 230, 145];

export function targetPrimary(task: OperationTask) {
  return task.account_id ? `账号 #${task.account_id}` : task.attempt_id ? `注册尝试 #${task.attempt_id}` : '';
}

export function targetSecondary(task: OperationTask) {
  return String(task.email_snapshot || task.email || '').trim();
}

export function stepText(task: OperationTask) {
  return failureStageText(task) || task.current_stage_label || label('stage', task.current_stage);
}

export function stepTitle(task: OperationTask) {
  return [
    task.current_stage_label || label('stage', task.current_stage),
    failureStageText(task),
    formatDuration(task.duration_ms),
  ]
    .filter(Boolean)
    .join(' · ');
}

export function batchId(task: OperationTask) {
  return String(task.bulk_batch_id || record(task.bulk_context).batch_id || '');
}

export function batchRound(task: OperationTask) {
  return String(task.bulk_round_id || record(task.bulk_context).round_id || '');
}
