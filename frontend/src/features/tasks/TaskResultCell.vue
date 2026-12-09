<script setup lang="ts">
import {computed, useId} from 'vue';
import {HoverCardContent, HoverCardPortal, HoverCardRoot, HoverCardTrigger} from 'reka-ui';
import type {OperationTask} from '../../api/tasks';
import ListCell from '../../components/ListCell.vue';
import {shortErrorLabel} from '../../shared/errorLabels';
import {errorText, resultDetails} from './presentation';
import {taskResultSummary} from './resultSummary';
import {diagnosticFacts, reasonLabel} from './diagnostic';

const props = defineProps<{task: OperationTask}>();
const detailsId = useId();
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

function scrollDetails(event: KeyboardEvent) {
  if (event.altKey || event.ctrlKey || event.metaKey) return;
  const content = document.getElementById(detailsId);
  if (!content) return;
  const offsets: Record<string, number> = {ArrowUp: -40, ArrowDown: 40,
    PageUp: -content.clientHeight, PageDown: content.clientHeight,
    Home: -content.scrollHeight, End: content.scrollHeight};
  const offset = offsets[event.key];
  if (offset === undefined) return;
  event.preventDefault();
  content.scrollTop += offset;
}
</script>

<template>
  <HoverCardRoot v-if="details.length" v-slot="{open}" :open-delay="150" :close-delay="150" enable-touch>
    <HoverCardTrigger as-child>
      <button type="button" class="tc-result-trigger" :aria-describedby="open ? detailsId : undefined" @keydown="scrollDetails">
        <ListCell :text="summary.label" :secondary="summary.secondary" :tone="summary.tone" title=""/>
      </button>
    </HoverCardTrigger>
    <HoverCardPortal>
      <HoverCardContent :id="detailsId" class="tc-result-popover list-result-details" role="tooltip" side="top" align="start" :side-offset="6" :collision-padding="12" hide-when-detached>
        <p v-for="(paragraph, index) in details" :key="index">{{ paragraph }}</p>
      </HoverCardContent>
    </HoverCardPortal>
  </HoverCardRoot>
  <ListCell v-else :text="summary.label" :secondary="summary.secondary" :tone="summary.tone"/>
</template>

<style scoped>
.tc-result-trigger {display:block;min-width:0;min-height:0;width:100%;max-width:100%;margin:0;padding:0;border:0;border-radius:4px;background:transparent;box-shadow:none;text-align:left;font:inherit;cursor:help}
.tc-result-trigger:hover {background:transparent;box-shadow:none}
.tc-result-trigger:focus-visible {outline:2px solid var(--ui-color-brand);outline-offset:3px}
:global(.tc-result-popover) {box-sizing:border-box;z-index:1200;width:420px;max-width:min(calc(100vw - 24px),var(--reka-hover-card-content-available-width,420px));max-height:min(360px,var(--reka-hover-card-content-available-height,60dvh));overflow:auto;overscroll-behavior:contain;margin:0;padding:14px;border:1px solid var(--ui-color-border);border-radius:12px;background:var(--ui-color-surface);color:var(--ui-color-text-secondary);box-shadow:0 12px 32px rgb(17 19 33 / 12%),0 2px 8px rgb(17 19 33 / 5%);font:13px/1.6 var(--ui-font-sans);white-space:pre-wrap;overflow-wrap:anywhere}
:global(.tc-result-popover p) {margin:0}
:global(.tc-result-popover p+p) {margin-top:8px}
</style>
