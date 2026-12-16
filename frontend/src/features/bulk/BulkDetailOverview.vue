<script setup lang="ts">
import { computed } from 'vue';
import type { BulkRecord } from './contracts';
import {
  badgeTone,
  label,
  number,
  numeric,
  object,
  operationKey,
  operationLabel,
} from './bulkDetailPresentation';

const props = defineProps<{
  detail: BulkRecord;
  rounds: BulkRecord[];
  roundsCursor: string | null;
  roundsLoading: boolean;
  roundId?: string;
  resultState?: string;
  paused: boolean;
  ended: boolean;
  counts: Record<string, number>;
  unsuccessfulCount: number;
  formatDateTime: (value: unknown) => string;
  controlDisabled: (action: string) => boolean;
}>();

const emit = defineEmits<{
  setRound: [id: string];
  moreRounds: [];
  copyBatch: [fixed: boolean];
  control: [action: string, event: Event];
  filterState: [state: string];
}>();

const controlActions = [
  ['pause', '暂停批次', 'pause'],
  ['resume', '继续批次', 'resume'],
  ['cancel_not_started', '取消排队账号', 'cancel'],
  ['request_stop', '停止正在执行', 'stop'],
];

const completedCount = computed(() =>
  ['success', 'partial_success', 'failed', 'not_executed', 'cancelled'].reduce(
    (n, key) => n + (props.counts[key] || 0),
    0,
  ),
);

const activeCount = computed(() =>
  ['pending_submit', 'waiting_account', 'queued', 'running', 'waiting'].reduce(
    (n, key) => n + (props.counts[key] || 0),
    0,
  ),
);

const totalCount = computed(() => numeric(props.detail.target_count) ?? 0);

const progressPercent = computed(() =>
  totalCount.value > 0 ? Math.min(100, Math.round((100 * completedCount.value) / totalCount.value)) : 0,
);

const progressSegments = computed(() => {
  if (!totalCount.value) return [];
  return [
    { key: 'success', value: props.counts.success || 0 },
    { key: 'partial', value: props.counts.partial_success || 0 },
    { key: 'failed', value: props.counts.failed || 0 },
    { key: 'active', value: activeCount.value },
    { key: 'other', value: (props.counts.not_executed || 0) + (props.counts.cancelled || 0) },
  ]
    .filter((seg) => seg.value > 0)
    .map((seg) => ({ key: seg.key, width: `${(100 * seg.value) / totalCount.value}%` }));
});

const selectedRound = computed(() => props.rounds.find((round) => round.id === props.roundId));

const canCopyQuery = computed(() =>
  Boolean(
    object(props.detail.selection_summary).query ||
    props.detail.query_spec ||
    object(props.detail.selection).query_spec,
  ),
);

const unsuccessfulFilter = computed(() => {
  if ((props.counts.failed || 0) > 0 || !props.counts.partial_success) return 'failed';
  return 'partial_success';
});

function toggleFilter(targetState: string) {
  emit('filterState', props.resultState === targetState ? '' : targetState);
}
</script>
<template>
  <section class="bulk-card bulk-overview">
    <div class="bulk-detail-toolbar">
      <div class="bulk-detail-meta">
        <span
          class="ui-badge bulk-badge"
          :class="`ui-badge--${badgeTone(paused ? 'paused' : object(detail.control).state || detail.control_state || detail.state)}`"
        >
          {{
            label(paused ? 'paused' : object(detail.control).state || detail.control_state || detail.state)
          }}
        </span>
        <span class="bulk-pill">{{ operationLabel(operationKey(detail)) }}</span>
        <span>创建于 {{ formatDateTime(detail.created_at) }}</span>
        <details class="bulk-detail-settings">
          <summary>范围与设置</summary>
          <dl>
            <dt>名单生成</dt>
            <dd>
              {{ formatDateTime(object(detail.selection_summary).selection_at || detail.selection_at) }}
            </dd>
            <dt>配置版本</dt>
            <dd>
              {{ object(detail.effective_settings).config_revision || detail.config_revision || '—' }}
            </dd>
            <dt>结果更新</dt>
            <dd>{{ formatDateTime(detail.projected_at) }}</dd>
          </dl>
        </details>
        <span
          v-if="object(detail.projection).state && object(detail.projection).state !== 'current'"
          class="bulk-pill"
          >汇总同步中</span
        >
      </div>
      <div class="bulk-actions">
        <label class="bulk-round-picker">
          <span class="bulk-sr-only">结果视图</span>
          <select
            :value="roundId || 'current'"
            aria-label="结果视图"
            @change="emit('setRound', ($event.target as HTMLSelectElement).value)"
          >
            <option value="current">当前结果</option>
            <option v-for="round in rounds" :key="String(round.id)" :value="String(round.id)">
              {{ Number(round.round_no) === 1 ? '首轮' : '重跑 ' + (Number(round.round_no) - 1) }} ·
              {{ label(round.state) }} ·
              {{ round.target_count == null ? '准备中' : number(round.target_count) + ' 个' }}
            </option>
            <option v-if="roundId && !selectedRound" :value="roundId">所选轮次 #{{ roundId }}</option>
          </select>
        </label>
        <button
          v-if="roundsCursor || roundsLoading"
          type="button"
          class="ui-button"
          data-bulk-action="more-rounds"
          :disabled="!roundsCursor || roundsLoading"
          @click="emit('moreRounds')"
        >
          {{ roundsLoading ? '加载中…' : '更多轮次' }}
        </button>
        <button
          type="button"
          class="ui-button"
          data-bulk-action="copy-targets"
          @click="emit('copyBatch', true)"
        >
          同一名单再次执行
        </button>
        <button
          type="button"
          class="ui-button"
          data-bulk-action="copy-query"
          :disabled="!canCopyQuery"
          @click="emit('copyBatch', false)"
        >
          复制条件新建
        </button>
      </div>
    </div>
    <div class="bulk-progress-panel">
      <div
        v-if="totalCount > 0"
        class="bulk-multi-bar"
        role="progressbar"
        :aria-valuenow="progressPercent"
        aria-valuemin="0"
        aria-valuemax="100"
        :aria-label="`批次总体进度 ${progressPercent}%`"
      >
        <span
          v-for="seg in progressSegments"
          :key="seg.key"
          :class="`is-${seg.key}`"
          :style="{ width: seg.width }"
        ></span>
      </div>
      <div class="bulk-control-strip">
        <div class="bulk-control-copy">
          <p class="bulk-view-note">
            <strong
              >已结束 {{ number(completedCount) }} / {{ number(detail.target_count) }} 个（{{
                progressPercent
              }}%）</strong
            >
            <span v-if="!ended && !paused">{{ number(activeCount) }} 个进行中</span>
            <span v-if="selectedRound?.completion_reason === 'cancelled_before_freeze'"
              >本轮在名单生成前取消，当前结果未改变。</span
            >
            <span v-else-if="roundId">仅展示该轮名单及执行结果。</span>
            <span v-else>每个账号保留最近一轮结果</span>
          </p>
          <p v-if="paused && !ended" class="bulk-view-note">未开始的账号等待继续，已开始的账号继续收尾。</p>
        </div>
        <div v-if="!ended" class="bulk-actions" role="group" aria-label="运行控制">
          <template v-for="[action, title, selector] in controlActions" :key="action">
            <button
              v-if="!(action === 'pause' && paused) && !(action === 'resume' && !paused)"
              type="button"
              class="ui-button"
              :class="{ 'ui-button--danger': ['cancel', 'stop'].includes(selector!) }"
              :data-bulk-action="selector"
              :disabled="controlDisabled(action!)"
              @click="emit('control', action!, $event)"
            >
              {{ title }}
            </button>
          </template>
        </div>
      </div>
    </div>
    <div class="bulk-summary-grid" role="group" aria-label="按结果筛选账号">
      <button
        type="button"
        class="bulk-summary-item"
        :class="{ 'is-selected': !resultState }"
        data-bulk-summary-filter=""
        @click="emit('filterState', '')"
      >
        <span>账号总数</span>
        <strong>{{ number(detail.target_count) }}</strong>
      </button>
      <button
        type="button"
        class="bulk-summary-item is-active"
        :class="{ 'is-selected': resultState === 'running' }"
        data-bulk-summary-filter="running"
        @click="toggleFilter('running')"
      >
        <span>进行中</span>
        <strong>{{ activeCount }}</strong>
      </button>
      <button
        type="button"
        class="bulk-summary-item is-success"
        :class="{ 'is-selected': resultState === 'success' }"
        data-bulk-summary-filter="success"
        @click="toggleFilter('success')"
      >
        <span>成功</span>
        <strong>{{ counts.success || 0 }}</strong>
      </button>
      <button
        type="button"
        class="bulk-summary-item"
        :class="[
          unsuccessfulCount > 0 ? 'is-danger' : 'is-warning',
          { 'is-selected': resultState === unsuccessfulFilter && unsuccessfulCount > 0 },
        ]"
        :data-bulk-summary-filter="unsuccessfulFilter"
        @click="toggleFilter(unsuccessfulFilter)"
      >
        <span>未成功</span>
        <strong>{{ unsuccessfulCount }}</strong>
      </button>
    </div>
  </section>
</template>
