<script setup lang="ts">
import {computed} from 'vue';
import type {OperationTask} from '../../api/tasks';
import ListResult from '../../components/ListResult.vue';
import {shortErrorLabel} from '../../shared/errorLabels';
import {errorText, resultDetails} from './presentation';
import {taskResultSummary} from './resultSummary';
import {diagnosticFacts, reasonLabel} from './diagnostic';

const props = defineProps<{task: OperationTask}>();
const summary = computed(() => taskResultSummary(props.task, shortErrorLabel(props.task.error_info)));
const details = computed(() => {
  if (['ready', 'stale'].includes(String(props.task.diagnostic_state))) {
    const diagnostic = props.task.diagnostic;
    return [diagnostic?.primary ? reasonLabel(diagnostic.primary.reason_code) : '',
      ...(diagnostic ? diagnosticFacts(diagnostic) : []),
      props.task.error_message ? `原始记录：${props.task.error_message}` : ''].filter(Boolean);
  }
  return [...new Set([
  resultDetails(props.task),
  props.task.error_info?.display_code,
  props.task.error_info?.cause_display_code,
  props.task.error_info || props.task.error_message ? errorText(props.task.error_info, props.task.error_message) : '',
  props.task.error_message,
  props.task.error_code,
  props.task.error_info?.code,
  props.task.error_info?.cause_code,
].filter((value): value is string => !!value))];
});
</script>

<template>
  <ListResult v-bind="summary" :title="details.join('\n')">
    <template #details><p v-for="(paragraph, index) in details" :key="index">{{ paragraph }}</p></template>
  </ListResult>
</template>
