<script setup lang="ts">
import { computed } from 'vue';
import type { TaskId } from '../../../api/tasks';
import { stepId, stepLabel, type DetailTab, type Step, type WindowMode } from './model';

const props = defineProps<{
  tab: DetailTab;
  steps: Step[];
  stepFilter: string | null;
  eventsMode: WindowMode;
  logsMode: WindowMode;
  eventsLoading: boolean;
  logsLoading: boolean;
  runId: TaskId | null;
}>();

const emit = defineEmits<{
  selectTab: [DetailTab];
  clearFilter: [];
  loadWindow: ['start' | 'tail'];
}>();

const tabs: { id: DetailTab; label: string }[] = [
  { id: 'events', label: '事件时间线' },
  { id: 'logs', label: '运行日志' },
  { id: 'artifacts', label: '诊断资源' },
];

const selectedStep = computed(() =>
  props.steps.find(
    (step) =>
      stepId(step) === props.stepFilter ||
      !!(props.stepFilter && step.raw_stages?.includes(props.stepFilter)),
  ),
);

function tabKeys(event: KeyboardEvent) {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
  const index = tabs.findIndex((item) => item.id === props.tab);
  const next =
    event.key === 'Home'
      ? 0
      : event.key === 'End'
        ? tabs.length - 1
        : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
  event.preventDefault();
  emit('selectTab', tabs[next]!.id);
  (event.currentTarget as HTMLElement)
    .querySelector<HTMLButtonElement>(`[data-detail-tab="${tabs[next]!.id}"]`)
    ?.focus();
}
</script>
<template>
  <div class="tc-detail-view-toolbar">
    <div class="tc-detail-tabs" role="tablist" aria-label="任务详情视图" @keydown="tabKeys">
      <button
        v-for="item in tabs"
        :id="`tc-detail-tab-${item.id}`"
        :key="item.id"
        type="button"
        role="tab"
        :data-detail-tab="item.id"
        :aria-selected="tab === item.id"
        :aria-controls="`tc-detail-panel-${item.id}`"
        :tabindex="tab === item.id ? 0 : -1"
        @click="emit('selectTab', item.id)"
      >
        {{ item.label }}
      </button>
    </div>
    <div class="tc-detail-filter" :class="{ 'is-active': !!stepFilter }">
      <span
        >当前查看：<strong>{{
          selectedStep ? stepLabel(selectedStep) : stepFilter || '全流程'
        }}</strong></span
      ><button v-if="stepFilter" type="button" @click="emit('clearFilter')">清除步骤筛选</button>
    </div>
    <div v-if="tab !== 'artifacts'" class="tc-detail-read-toolbar">
      <button
        type="button"
        :aria-pressed="(tab === 'events' ? eventsMode : logsMode) === 'start'"
        :disabled="eventsLoading || logsLoading || !runId"
        @click="emit('loadWindow', 'start')"
      >
        从头加载</button
      ><button
        type="button"
        :aria-pressed="(tab === 'events' ? eventsMode : logsMode) === 'tail'"
        :disabled="eventsLoading || logsLoading || !runId"
        @click="emit('loadWindow', 'tail')"
      >
        最近记录
      </button>
    </div>
  </div>
</template>
