import type { RegistrationJob } from '../../api/registration';
import { phaseState, phaseSteps } from '../tasks/detail/flowPresentation';
import { formatDateTime, formatDuration } from '../tasks/presentation';
import { object, progressLabel, stepDuration, stepLabel, type Step } from '../tasks/detail/model';

type RawProgressStep = Record<string, unknown>;
type StepAttempt = Record<string, unknown>;

export function normalizeProgressSteps(
  job?: Pick<RegistrationJob, 'progress' | 'progress_snapshot' | 'progress_v2' | 'progress_steps'> | null,
): Step[] {
  const snapshot = [job?.progress, job?.progress_snapshot, job?.progress_v2]
    .map(object)
    .find((value) => Array.isArray(value.main_steps));
  const list: RawProgressStep[] = Array.isArray(snapshot?.main_steps)
    ? snapshot.main_steps.map(object)
    : Object.entries(object(job?.progress_steps)).map(([id, value]) => ({ id, ...object(value) }));
  return phaseSteps(
    list.map((step, index) => {
      const id = String(step.id || step.step_id || step.key || `step-${index + 1}`);
      return {
        ...step,
        id,
        label: String(step.label || step.name || step.id || step.step_id || id),
        state: String(step.state || 'pending'),
      } as Step;
    }),
  );
}

export function computeStepCols(count: number): number {
  if (count <= 1) return 1;
  if (count === 2) return 2;
  if (count === 3 || count === 6) return 3;
  if (count === 4 || count === 7 || count === 8) return 4;
  return 5;
}

export const formatStepDuration = (step: Step): string => formatDuration(stepDuration(step));

export function formatStepDeps(step: Step, steps: Step[]): string {
  const parts: string[] = [];
  if (step.depends_on?.length) {
    parts.push(
      '前置：' +
        step.depends_on
          .map((id) => {
            const related = steps.find((s) => s.id === id || s.id === id || (s.step_id || s.id) === id);
            return related ? stepLabel(related) : id;
          })
          .join('、'),
    );
  }
  if (step.execution?.condition?.label) parts.push('条件：' + step.execution.condition.label);
  if (step.execution?.parallel_group) parts.push('并行：' + step.execution.parallel_group);
  return parts.join(' · ');
}

export function formatPauseSummary(step: Step): string {
  const pause = object(step.debug_pause);
  return pause.state === 'paused'
    ? `调试暂停 · 等待结束调试${pause.paused_at ? ` · 暂停于 ${formatDateTime(pause.paused_at)}` : ' · 暂停时间未记录'}${pause.hold_until ? ` · 保留至 ${formatDateTime(pause.hold_until)}` : ''}`
    : '';
}

export function formatStepTooltip(step: Step, inline: boolean): string {
  const attempts: StepAttempt[] = Array.isArray(step.attempts) ? step.attempts.map(object) : [],
    children = step.children || [],
    stageLabel = (attempt: StepAttempt) =>
      String(
        attempt.raw_stage_label ||
          children.find((child) => child.id === attempt.raw_stage)?.label ||
          attempt.raw_stage ||
          '阶段',
      );
  const observedStages = [...new Set(attempts.map(stageLabel))];
  return [
    `${stepLabel(step)} · ${phaseState(step)}`,
    formatPauseSummary(step),
    step.reason || step.message || '',
    `开始：${formatDateTime(step.started_at)}`,
    `结束：${formatDateTime(step.completed_at)}`,
    `耗时：${formatStepDuration(step)}`,
    observedStages.length ? `已记录阶段：${observedStages.join('、')}` : '',
    children.length ? `子步骤（${children.length}）` : '',
    ...children.map(
      (child) =>
        `${stepLabel(child)} · ${phaseState(child)} · ${formatStepDuration(child)}${child.reason || child.message ? `\n${child.reason || child.message}` : ''}`,
    ),
    attempts.length ? `阶段事件（${attempts.length} 条）` : '',
    ...attempts.map(
      (attempt: StepAttempt, index: number) =>
        `${index + 1}. ${stageLabel(attempt)} · ${progressLabel(attempt.display_status || attempt.state)}${attempt.created_at ? ` · ${formatDateTime(attempt.created_at)}` : attempt.event_time_known === false ? ' · 发生时间未记录' : ''}${attempt.message ? `\n${String(attempt.message)}` : ''}`,
    ),
    inline ? '点击步骤查看阶段摘要' : '点击步骤查看对应日志',
  ]
    .filter(Boolean)
    .join('\n');
}
