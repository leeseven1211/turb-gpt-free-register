<script setup lang="ts">
import { computed, ref, watch } from 'vue';
import type { DailyRegistrationStatsState } from './contracts';
import type { DailyRegistrationQuery, RecentDataDays } from '../../api/dashboard';
import DailyRegistrationChart from './DailyRegistrationChart.vue';
import {
  buildChartRows,
  buildDailySummary,
  displayCount,
  shareLabel,
  type RangeMode,
} from './dailyRegistrationChart';

const props = defineProps<{
  state: DailyRegistrationStatsState;
}>();

const mode = ref<RangeMode>(
  props.state.requestedRange
    ? props.state.requestedRange.recentDataDays !== undefined
      ? (String(props.state.requestedRange.recentDataDays) as RangeMode)
      : 'custom'
    : props.state.data?.recent_data_days
      ? (String(props.state.data.recent_data_days) as RangeMode)
      : '3',
);
const customFrom = ref('');
const customTo = ref('');
const selectedDate = ref('');
const rows = computed(() => (Array.isArray(props.state.data?.rows) ? props.state.data!.rows! : []));
const chartRows = computed(() => buildChartRows(rows.value));
const hiddenDataDays = computed(() => rows.value.length - chartRows.value.length);
const dataRange = computed(() => ({
  from: props.state.data?.date_from || rows.value[0]?.date || '',
  to: props.state.data?.date_to || rows.value[rows.value.length - 1]?.date || '',
}));
const rangeLabel = computed(() => {
  if (!dataRange.value.from || !dataRange.value.to)
    return props.state.data ? '暂无有账号数据的日期' : '日期范围待返回';
  const range = `${dataRange.value.from} 至 ${dataRange.value.to}`;
  if (!props.state.data?.recent_data_days) return range;
  const count = props.state.data.data_day_count ?? chartRows.value.length;
  return `${range} · 实际 ${count} 个有数据日`;
});
const cohortLabel = computed(() => props.state.data?.cohort_basis_label || '按账号首次入库日期统计');
const updatedLabel = computed(() =>
  props.state.updatedAt
    ? `更新于 ${new Date(props.state.updatedAt).toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Asia/Shanghai' })}`
    : props.state.loading
      ? '正在读取…'
      : '尚未读取',
);
const errorLabel = computed(() =>
  props.state.error && props.state.data
    ? `${props.state.error}，当前仍显示上次成功的统计。`
    : props.state.error,
);
const customRangeError = computed(() =>
  mode.value === 'custom' && Boolean(customFrom.value && customTo.value && customFrom.value > customTo.value)
    ? '开始日期不能晚于结束日期'
    : '',
);
const selectedRow = computed(
  () => chartRows.value.find((item) => item.row.date === selectedDate.value) || null,
);
const summary = computed(() => buildDailySummary(props.state.data));

function selectDate(date: string) {
  selectedDate.value = date;
}
function choosePreset(value: Exclude<RangeMode, 'custom'>) {
  mode.value = value;
  void props.state.load({ recentDataDays: Number(value) as RecentDataDays });
}
function chooseCustom() {
  mode.value = 'custom';
  customFrom.value = props.state.displayedRange?.from || dataRange.value.from;
  customTo.value = props.state.displayedRange?.to || dataRange.value.to;
}
function applyCustom() {
  if (mode.value === 'custom' && customFrom.value && customTo.value && customFrom.value <= customTo.value)
    void props.state.load({ from: customFrom.value, to: customTo.value });
}
watch(
  () => props.state.requestedRange,
  (query: DailyRegistrationQuery | null) => {
    if (query)
      mode.value =
        query.recentDataDays !== undefined ? (String(query.recentDataDays) as RangeMode) : 'custom';
  },
);
watch(
  chartRows,
  (value) => {
    if (!value.some((item) => item.row.date === selectedDate.value))
      selectedDate.value = value[0]?.row.date || '';
  },
  { immediate: true },
);
</script>

<template>
  <section class="daily-stats" aria-labelledby="daily-registration-title">
    <header class="daily-stats-head">
      <div>
        <h2 id="daily-registration-title">每日账号注册与优惠</h2>
        <p>北京时间 · {{ cohortLabel }} · 包含归档账号</p>
      </div>
      <div class="daily-stats-meta">
        <span data-daily-range>{{ rangeLabel }}</span><span>{{ updatedLabel }}</span>
      </div>
    </header>
    <div class="daily-stats-controls" role="group" aria-label="统计日期范围">
      <div class="daily-range-group">
        <button
          v-for="days in ['3', '7', '30'] as const"
          :key="days"
          type="button"
          :data-daily-range-3="days === '3' ? '' : undefined"
          :data-daily-range-7="days === '7' ? '' : undefined"
          :data-daily-range-30="days === '30' ? '' : undefined"
          :class="{ active: mode === days }"
          :aria-pressed="mode === days"
          @click="choosePreset(days)"
        >
          最近 {{ days }} 个有数据日
        </button>
        <button
          type="button"
          data-daily-range-custom
          :class="{ active: mode === 'custom' }"
          :aria-pressed="mode === 'custom'"
          @click="chooseCustom"
        >
          自定义
        </button>
      </div>
      <template v-if="mode === 'custom'"
        ><label
          >开始日期<input
            v-model="customFrom"
            aria-label="开始日期"
            type="date"
            @change="applyCustom" /></label
        ><label
          >结束日期<input v-model="customTo" aria-label="结束日期" type="date" @change="applyCustom" /></label
        ><span v-if="customRangeError" class="daily-range-invalid" data-daily-range-invalid role="alert">{{
          customRangeError
        }}</span></template
      >
    </div>
    <div v-if="state.error" class="daily-stats-error" data-daily-error role="alert">
      <span>{{ errorLabel }}</span><button
        type="button"
        data-daily-retry
        :disabled="state.loading"
        @click="state.load()"
      >
        重试
      </button>
    </div>
    <div v-if="state.data && !state.scopeCurrent" class="daily-stats-stale" data-daily-stale role="status">
      {{
        state.loading
          ? '正在读取新日期范围，当前仍显示上一成功范围。'
          : '新日期范围读取失败，当前仍显示上一成功范围，请重试。'
      }}
    </div>
    <div v-if="state.loading && !state.data" class="daily-stats-loading" aria-live="polite">
      正在读取每日账号与优惠统计…
    </div>
    <template v-else-if="state.data">
      <DailyRegistrationChart
        v-if="chartRows.length"
        :chart-rows="chartRows"
        :hidden-data-days="hiddenDataDays"
        :selected-date="selectedDate"
        @select="selectDate"
      />
      <p v-else class="daily-stats-empty">所选日期暂无账号统计。</p>
      <div v-if="selectedRow" class="daily-selected-detail" data-daily-selected-detail>
        <div class="daily-selected-head">
          <span class="daily-selected-date">{{ selectedRow.row.date }}</span>
          <strong>账号 {{ displayCount(selectedRow.total) }}</strong>
        </div>
        <div v-if="selectedRow.segments.length" class="daily-selected-pills">
          <span v-for="segment in selectedRow.segments" :key="segment.key" class="daily-selected-pill">
            <i :style="{ backgroundColor: segment.color }"></i>
            <span>{{ segment.label }}</span>
            <strong>{{ displayCount(segment.count) }}</strong>
            <small>{{ shareLabel(segment.percent) }}</small>
          </span>
        </div>
        <span v-else class="daily-selected-pending">优惠数据待查</span>
      </div>
      <div v-if="summary" class="daily-stats-summary" data-daily-summary>
        <strong>区间汇总</strong>
        <span v-if="summary.values"
          >账号 {{ displayCount(summary.total) }} · 有优惠 {{ displayCount(summary.values[0]?.count) }}（{{
            shareLabel(summary.share)
          }}） · 无优惠 {{ displayCount(summary.values[1]?.count) }} · 待确认
          {{ displayCount(summary.values[2]?.count) }}</span
        >
        <span v-else>账号 {{ displayCount(summary.total) }} · 优惠数据待查</span>
      </div>
    </template>
  </section>
</template>

<style scoped src="./styles/dailyStatsShell.css"></style>
