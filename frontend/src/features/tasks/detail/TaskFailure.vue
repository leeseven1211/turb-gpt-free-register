<script setup lang="ts">
import { computed } from 'vue';
import type { OperationRun, TaskId } from '../../../api/tasks';
import DiagnosticPanel from './DiagnosticPanel.vue';
import { errorText, label } from '../presentation';
import { failureIsInferred, failureMessage, text, type Failure } from './model';

const props = defineProps<{
  failure?: Failure | null;
  execution?: Pick<
    OperationRun,
    'error_message' | 'error_info' | 'diagnostic' | 'diagnostic_state' | 'diagnostic_revision'
  > | null;
  status?: string | null;
  suppressInferredFailure?: boolean;
}>();
const emit = defineEmits<{ child: [TaskId, TaskId | null] }>();
const inferredFailure = computed(() =>
  props.failure && failureIsInferred(props.failure) ? props.failure : null,
);
const effectiveFailure = computed(() =>
  props.suppressInferredFailure && inferredFailure.value ? null : props.failure,
);
const normalize = (value: unknown) => text(value).replace(/\s+/g, ' ').trim();
const executionMatchesInferredFailure = computed(() => {
  const failure = inferredFailure.value;
  const execution = props.execution;
  if (!props.suppressInferredFailure || !failure || !execution) return false;
  const failureMessage = normalize(failure.message);
  const executionMessage = normalize(execution.error_message);
  const failureCode = normalize(failure.error_info?.display_code || failure.error_info?.code);
  const executionCode = normalize(execution.error_info?.display_code || execution.error_info?.code);
  const diagnosticPlaceholder =
    /^SYS-DIAG-/i.test(executionCode) || /_diagnostics_missing$/.test(executionCode);
  if (!diagnosticPlaceholder || !failureCode || failureCode !== executionCode) return false;
  const failureCause = normalize(failure.error_info?.cause_summary || failure.error_info?.summary);
  const executionCause = normalize(execution.error_info?.cause_summary || execution.error_info?.summary);
  if (failureCause && executionCause && failureCause !== executionCause) return false;
  if (!executionMessage) return true;
  return !!failureMessage && executionMessage === failureMessage;
});
const effectiveExecution = computed(() => (executionMatchesInferredFailure.value ? null : props.execution));
const hasExecutionError = computed(
  () => !!(effectiveExecution.value?.error_message || effectiveExecution.value?.error_info),
);
const countryFailures = computed(() =>
  (effectiveFailure.value?.country_failures || []).filter((item) => text(item.country).trim()),
);
const primaryFailure = computed(() => {
  const failure = effectiveFailure.value;
  if (!failure) return '';
  return countryFailures.value.length && !failure.error_info?.auto_refresh_at_failed
    ? `${countryFailures.value.length} 个国家查询失败，展开查看具体原因`
    : failureMessage(failure);
});
const ignoredStages = ['unknown', 'complete', 'result', 'event', 'queued'];
const failureLocation = computed(() => {
  const failure = effectiveFailure.value;
  if (!failure) return '';
  const rawStage = failure.stage?.replace(/_result$/, '');
  const classifiedStage = failure.error_info?.stage?.replace(/_result$/, '');
  const autoRefreshFailed = failure.error_info?.auto_refresh_at_failed === true;
  const coarseClassified =
    classifiedStage === 'preflight' && !!failure.step_id && failure.step_id !== 'preflight';
  if (
    !autoRefreshFailed &&
    !coarseClassified &&
    classifiedStage &&
    !ignoredStages.includes(classifiedStage) &&
    classifiedStage !== rawStage
  ) {
    return label('stage', classifiedStage);
  }
  const mainLabel = failure.label
    ? label('stage', failure.label) || failure.label
    : failure.step_id
      ? label('stage', failure.step_id)
      : '阶段记录缺失';
  const candidateSubStage = autoRefreshFailed
    ? rawStage && !ignoredStages.includes(rawStage) && rawStage !== 'refresh_token'
      ? rawStage
      : classifiedStage
    : rawStage;
  const subLabel =
    candidateSubStage &&
    !ignoredStages.includes(candidateSubStage) &&
    !(autoRefreshFailed && ['refresh_token', 'plan_check', 'plan_request'].includes(candidateSubStage))
      ? label('stage', candidateSubStage)
      : '';
  return subLabel && subLabel !== mainLabel ? `${mainLabel} · ${subLabel}` : mainLabel;
});
const executionSummary = computed(() =>
  hasExecutionError.value
    ? errorText(effectiveExecution.value?.error_info, effectiveExecution.value?.error_message)
    : '',
);
const sameFailure = computed(() => {
  if (!effectiveFailure.value || !hasExecutionError.value) return false;
  // 同一原因可在执行结果保留原文、在步骤快照增加分类；只在已有内容确实对应时合并摘要。
  const failure = effectiveFailure.value;
  const info = failure.error_info;
  const runInfo = effectiveExecution.value?.error_info;
  const rawFailure = normalize(failure.message);
  const rawExecution = normalize(effectiveExecution.value?.error_message);
  if (rawFailure && rawExecution && rawFailure !== rawExecution) return false;
  if (info?.cause_summary && runInfo?.cause_summary)
    return normalize(info.cause_summary) === normalize(runInfo.cause_summary);
  if (rawFailure && rawExecution) return rawFailure === rawExecution;
  const cause = normalize(info?.cause_summary || info?.summary || failure.message);
  return (
    !!cause &&
    cause === normalize(runInfo?.cause_summary || runInfo?.summary || props.execution?.error_message)
  );
});
const evidence = computed(() => ({
  ...(effectiveFailure.value ? { failure: effectiveFailure.value } : {}),
  ...(hasExecutionError.value
    ? {
        execution: {
          error_message: effectiveExecution.value?.error_message,
          error_info: effectiveExecution.value?.error_info,
        },
      }
    : {}),
}));
</script>

<template>
  <DiagnosticPanel
    v-if="execution?.diagnostic_state === 'ready' || execution?.diagnostic_state === 'stale'"
    :diagnostic="execution.diagnostic"
    :state="execution.diagnostic_state"
    :revision="execution.diagnostic_revision"
    :raw="execution.error_message"
    @child="(taskId, runId) => emit('child', taskId, runId)"
  />
  <details v-else-if="effectiveFailure || hasExecutionError" class="tc-progress-failure tc-task-failure">
    <summary>
      <strong v-if="effectiveFailure"
        >{{ failureIsInferred(effectiveFailure) ? '历史失败位置' : '失败位置' }}：{{
          failureLocation
        }}</strong
      >
      <strong v-else>执行失败</strong>
      <span>{{ primaryFailure || executionSummary }}</span>
      <span v-if="effectiveFailure && hasExecutionError && !sameFailure" class="tc-failure-secondary"
        >执行错误：{{ executionSummary }}</span
      >
      <small v-if="effectiveExecution?.error_info?.display_code">{{
        effectiveExecution.error_info.display_code
      }}</small>
    </summary>
    <div class="tc-failure-body">
      <ul v-if="countryFailures.length">
        <li v-for="(country, index) in countryFailures" :key="index">
          {{ country.country }}：{{ country.summary || '诊断记录不完整' }}
        </li>
      </ul>
      <p v-if="effectiveFailure?.event_id">关联事件 {{ effectiveFailure.event_id }}</p>
      <p
        v-if="
          effectiveFailure?.reconcile_required ||
          ['request_unknown', 'attention_required'].includes(text(status))
        "
      >
        原请求证据已保留
      </p>
      <pre>{{ JSON.stringify(evidence, null, 2) }}</pre>
    </div>
  </details>
</template>
