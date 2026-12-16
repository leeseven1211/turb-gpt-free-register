<script setup lang="ts">
import { computed, ref } from 'vue';
import StepRelations from '../tasks/detail/StepRelations.vue';
import DiagnosticPanel from '../tasks/detail/DiagnosticPanel.vue';
import type { RegistrationJob } from '../../api/registration';
import type { TaskDiagnostic, TaskId } from '../../api/tasks';
import { phaseMarkers, phaseState } from '../tasks/detail/flowPresentation';
import { object, stepId, stepLabel, stepState, type Step } from '../tasks/detail/model';
import RegistrationStepDialog from './RegistrationStepDialog.vue';
import {
  computeStepCols,
  formatPauseSummary,
  formatStepDeps,
  formatStepDuration,
  formatStepTooltip,
  normalizeProgressSteps,
} from './registrationProgressPresentation';

const props = defineProps<{
  job: RegistrationJob;
  active: boolean;
  inline?: boolean;
  focusFailure?: boolean;
}>();
const emit = defineEmits<{ log: [string]; child: [TaskId, TaskId | null] }>();

const diagnosticRecord = computed(() => {
  const progress = object(props.job?.progress);
  if (typeof progress.diagnostic_state === 'string') {
    return {
      diagnostic_state: progress.diagnostic_state as RegistrationJob['diagnostic_state'],
      diagnostic: (progress.diagnostic ?? null) as TaskDiagnostic | null,
      diagnostic_revision:
        typeof progress.diagnostic_revision === 'number' ? progress.diagnostic_revision : undefined,
    };
  }
  return {
    diagnostic_state: props.job?.diagnostic_state,
    diagnostic: props.job?.diagnostic ?? null,
    diagnostic_revision: props.job?.diagnostic_revision,
  };
});
const steps = computed<Step[]>(() => normalizeProgressSteps(props.job));
const inspected = ref<Step>();
const selectedId = ref<string>();
const selected = computed(() => {
  if (!props.inline) return undefined;
  if (selectedId.value) return steps.value.find((step) => stepId(step) === selectedId.value);
  if (!props.focusFailure) return undefined;
  const recorded = String(object(object(props.job?.progress).failure).step_id || '');
  return (
    steps.value.find((step) => stepId(step) === recorded) ||
    steps.value.find((step) => stepState(step) === 'failed')
  );
});
function activateStep(step: Step) {
  if (props.inline) selectedId.value = stepId(step);
  else emit('log', stepId(step));
}
const stepCols = computed(() => computeStepCols(steps.value.length));
const stepDeps = (step: Step) => formatStepDeps(step, steps.value);
const tooltip = (step: Step) => formatStepTooltip(step, Boolean(props.inline));
</script>
<template>
  <div class="registration-progress">
    <DiagnosticPanel
      v-if="diagnosticRecord.diagnostic_state === 'ready' || diagnosticRecord.diagnostic_state === 'stale'"
      :diagnostic="diagnosticRecord.diagnostic"
      :state="diagnosticRecord.diagnostic_state"
      :revision="diagnosticRecord.diagnostic_revision"
      :raw="job.error_message"
      @child="(taskId, runId) => emit('child', taskId, runId)"
    />
    <div v-if="steps.length" class="registration-stage-heading">
      <h3 v-if="inline">执行阶段</h3>
      <p class="registration-step-note">按首次记录排列，不代表固定执行顺序</p>
    </div>
    <ul
      v-if="steps.length"
      class="registration-steps"
      :class="`is-count-${steps.length === 1 ? '1' : steps.length === 2 ? '2' : 'many'}`"
      :style="{ '--reg-step-cols': stepCols }"
      aria-label="注册执行阶段，排列不代表固定顺序"
    >
      <li
        v-for="step in steps"
        :key="stepId(step)"
        :class="[`is-${stepState(step)}`, { 'is-inspected': selected === step }]"
      >
        <button
          type="button"
          :title="tooltip(step)"
          :aria-pressed="inline ? selected === step : undefined"
          @click="activateStep(step)"
        >
          <strong class="registration-step-title">
            <span
              v-if="stepState(step) === 'success' || stepState(step) === 'recovered'"
              class="registration-step-mark"
              aria-hidden="true"
              >✓</span
            >
            <span
              v-else-if="
                ['failed', 'request_unknown', 'manual_reconcile', 'password_confirmation_pending'].includes(
                  stepState(step),
                )
              "
              class="registration-step-mark"
              aria-hidden="true"
              >!</span
            >
            <span
              v-else-if="
                ['running', 'active', 'queued', 'waiting', 'awaiting_confirmation'].includes(stepState(step))
              "
              class="registration-step-dot is-pulse"
              aria-hidden="true"
            ></span>
            <span
              v-else-if="
                [
                  'stopped',
                  'interrupted',
                  'debug_paused',
                  'attention_required',
                  'partial_success',
                  'unconfirmed',
                  'record_incomplete',
                  'deferred',
                ].includes(stepState(step))
              "
              class="registration-step-dot is-warning"
              aria-hidden="true"
            ></span>
            <span v-else class="registration-step-dot is-muted" aria-hidden="true"></span>
            <span class="registration-step-name">{{ stepLabel(step) }}</span>
          </strong>
          <span class="registration-step-meta">
            <small class="registration-step-state">{{ phaseState(step) }}</small>
            <small data-registration-step-duration>耗时 {{ formatStepDuration(step) }}</small>
          </span>
          <small v-for="marker in phaseMarkers(step)" :key="marker" class="registration-step-marker">{{
            marker
          }}</small>
          <small v-if="formatPauseSummary(step)" class="registration-step-pause">{{
            formatPauseSummary(step)
          }}</small>
          <span v-if="stepDeps(step)" class="registration-step-dep">{{ stepDeps(step) }}</span>
        </button>
        <button
          v-if="!inline"
          type="button"
          :aria-label="`查看${stepLabel(step)}的关系与证据`"
          @click="inspected = step"
        >
          详情
        </button>
      </li>
    </ul>
    <div v-if="selected" class="registration-stage-selected" :data-tone="stepState(selected)">
      <div class="registration-stage-selected-info" aria-live="polite">
        <div class="registration-stage-selected-head">
          <strong>{{ stepLabel(selected) }}</strong>
          <span class="registration-stage-selected-state"> · {{ phaseState(selected) }}</span>
        </div>
        <p v-if="selected.reason || selected.message">{{ selected.reason || selected.message }}</p>
        <p
          v-else-if="
            focusFailure &&
            stepId(selected) === object(object(job.progress).failure).step_id &&
            object(object(job.progress).failure).message
          "
        >
          {{ object(object(job.progress).failure).message }}
        </p>
      </div>
      <div class="registration-batch-actions registration-stage-selected-actions">
        <button
          type="button"
          class="registration-stage-btn-detail"
          :aria-label="`查看${stepLabel(selected)}的关系与证据`"
          @click="inspected = selected"
        >
          阶段详情
        </button>
        <button type="button" class="registration-stage-btn-log" @click="emit('log', stepId(selected))">
          阶段日志
        </button>
      </div>
    </div>
    <p v-else-if="!steps.length" class="registration-step-note">暂无阶段记录，可查看任务日志。</p>
    <details v-if="steps.length" class="registration-relations-details">
      <summary>依赖与执行记录</summary>
      <div class="registration-relations-list">
        <div v-for="step in steps" :key="stepId(step)" class="registration-relations-item">
          <div class="registration-relations-head">
            <strong>{{ stepLabel(step) }}</strong>
            <span class="registration-relations-state">{{ phaseState(step) }}</span>
          </div>
          <StepRelations :step="step" :siblings="steps" />
        </div>
      </div>
    </details>
    <RegistrationStepDialog
      :step="inspected"
      :steps="steps"
      :active="active"
      @close="inspected = undefined"
    />
  </div>
</template>
