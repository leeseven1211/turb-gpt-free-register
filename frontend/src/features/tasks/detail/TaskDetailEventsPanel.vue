<script setup lang="ts">
import { computed } from 'vue';
import { formatDateTime, label } from '../presentation';
import {
  eventState,
  matchesStep,
  meaningfulDetail,
  object,
  orderedEvents,
  progressLabel,
  stepId,
  stepLabel,
  strings,
  text,
  type Step,
  type TaskEvent,
} from './model';

const props = defineProps<{
  active: boolean;
  events: TaskEvent[];
  steps: Step[];
  stepFilter: string | null;
  eventsError: string;
  eventsLoading: boolean;
  eventsEarlier: boolean;
  eventsMore: boolean;
}>();

const emit = defineEmits<{
  retry: [];
  loadNext: [];
}>();

const filteredEvents = computed(() =>
  orderedEvents(props.events.filter((event) => matchesStep(event, props.stepFilter, props.steps))),
);

function eventAssociation(event: TaskEvent): string {
  const detailFields = object(event.detail);
  const mainStep = text(event.main_step_id || detailFields.main_step_id);
  const rawStage = text(event.raw_stage || detailFields.raw_stage || event.stage);
  let associated = props.steps.filter((step) =>
    mainStep ? stepId(step) === mainStep : step.raw_stages?.includes(rawStage),
  );
  if (associated.length !== 1) {
    const eid = text(event.event_id || event.id);
    if (eid) {
      const byEventId = props.steps.filter((step) => strings(step.event_ids).includes(eid));
      if (byEventId.length === 1) associated = byEventId;
    }
  }
  if (
    associated.length !== 1 &&
    (rawStage === 'nested_live_check' ||
      ((rawStage === 'remote_request' || rawStage === 'reconcile') &&
        text(detailFields.action) === 'token_refresh'))
  ) {
    const fallback =
      props.steps.find((step) => stepId(step) === 'refresh_token') ||
      props.steps.find((step) => stepId(step) === 'access_token') ||
      props.steps.find((step) => stepId(step) === 'authenticate');
    if (fallback) return stepLabel(fallback);
  }
  if (associated.length !== 1 && (rawStage === 'queued' || text(event.event_type).startsWith('run.'))) {
    return '运行状态';
  }
  return associated.length === 1 ? stepLabel(associated[0]!) : '未关联步骤';
}

// 模板更新（读取状态、页签、滚动提示）不重复格式化整页事件和技术证据。
const eventRows = computed(() =>
  filteredEvents.value.map((event) => {
    const state = eventState(event);
    const fields = meaningfulDetail(event.detail);
    return {
      event,
      state,
      timestamp: formatDateTime(event.created_at),
      stageLabel: event.stage_label || label('stage', event.stage),
      association: eventAssociation(event),
      stateLabel: state ? progressLabel(state) : '记录',
      detailJson: fields ? JSON.stringify(fields, null, 2) : null,
    };
  }),
);
</script>
<template>
  <section
    v-show="active"
    id="tc-detail-panel-events"
    role="tabpanel"
    aria-labelledby="tc-detail-tab-events"
    tabindex="0"
  >
    <p v-if="eventsError" class="tc-detail-error" role="alert">
      事件读取失败：{{ eventsError
      }}<button type="button" :disabled="eventsLoading" @click="emit('retry')">重试</button>
    </p>
    <p v-if="eventsEarlier" class="tc-detail-notice">当前展示最近记录；更早历史可通过“从头加载”读取。</p>
    <div v-if="!filteredEvents.length" class="tc-detail-empty" role="status">
      {{ eventsLoading ? '正在读取事件…' : stepFilter ? '当前步骤暂无关联事件' : '此运行暂无事件' }}
    </div>
    <article
      v-for="row in eventRows"
      :key="row.event.id"
      :class="[
        'tc-event',
        {
          'tc-event--error': row.state === 'failed',
          'tc-event--success': row.state === 'success' || row.state === 'recovered',
          'tc-event--running': row.state === 'running',
          'tc-event--warning': [
            'stopped',
            'interrupted',
            'debug_paused',
            'attention_required',
            'queued',
          ].includes(row.state),
        },
      ]"
    >
      <div class="tc-event-meta">
        <time>{{ row.timestamp }}</time><span
          class="tc-event-level"
          :data-level="(row.event.level || 'INFO').toUpperCase()"
          >{{ row.event.level || 'INFO' }}</span
        ><strong class="tc-event-stage">{{ row.stageLabel }}</strong
        ><span v-if="row.association" class="tc-event-step">{{ row.association }}</span
        ><span class="tc-event-state" :data-state="row.state || 'info'">{{ row.stateLabel }}</span
        ><small class="tc-event-id">事件 {{ row.event.event_id || row.event.id }}</small>
      </div>
      <p>{{ row.event.message || '—' }}</p>
      <details v-if="row.detailJson" class="tc-technical">
        <summary>技术详情</summary>
        <pre>{{ row.detailJson }}</pre>
      </details>
    </article>
    <button
      v-if="eventsMore"
      class="tc-load-more"
      type="button"
      :disabled="eventsLoading"
      @click="emit('loadNext')"
    >
      {{ eventsLoading ? '正在读取…' : '继续加载后续事件' }}
    </button>
  </section>
</template>
