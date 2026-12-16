<script setup lang="ts">
import { computed } from 'vue';
import {
  buildActiveKinds,
  buildBarAria,
  buildLineSegments,
  buildShareMarkers,
  computeAxisScale,
  displayCount,
  SHARE_TICKS,
  shareLabel,
  type ChartRow,
} from './dailyRegistrationChart';

const props = defineProps<{
  chartRows: ChartRow[];
  hiddenDataDays: number;
  selectedDate: string;
}>();

const emit = defineEmits<{ select: [date: string] }>();

const scale = computed(() => computeAxisScale(props.chartRows));
const axisMax = computed(() => scale.value.axisMax);
const axisTicks = computed(() => scale.value.axisTicks);
const shareMarkers = computed(() => buildShareMarkers(props.chartRows));
const lineSegments = computed(() => buildLineSegments(props.chartRows));
const activeKinds = computed(() => buildActiveKinds(props.chartRows));
const showShareLegend = computed(() => shareMarkers.value.length > 0);

function barHeight(total: number | null): number {
  return Math.max(0, Math.min(100, ((total ?? 0) / axisMax.value) * 100));
}

function moveDate(event: KeyboardEvent, index: number) {
  const items = props.chartRows;
  let next: number;
  if (event.key === 'ArrowRight') next = Math.min(items.length - 1, index + 1);
  else if (event.key === 'ArrowLeft') next = Math.max(0, index - 1);
  else if (event.key === 'Home') next = 0;
  else if (event.key === 'End') next = items.length - 1;
  else return;
  event.preventDefault();
  const row = items[next]?.row;
  if (!row) return;
  emit('select', row.date);
  const buttons = (event.currentTarget as HTMLElement).parentElement?.querySelectorAll<HTMLButtonElement>(
    '[data-daily-bar]',
  );
  buttons?.[next]?.focus({ preventScroll: true });
  buttons?.[next]?.scrollIntoView?.({ block: 'nearest', inline: 'nearest' });
}
</script>

<template>
  <div class="daily-chart-card">
    <div class="daily-section-heading">
      <div>
        <h3 id="daily-combined-title">每日账号数与优惠占比</h3>
        <p class="daily-chart-note">
          <span>柱形：账号数<template v-if="activeKinds.length">（按优惠拆分）</template></span
          ><span v-if="showShareLegend">柱顶：账号数 / 优惠占比</span><span v-else>柱顶：账号数</span
          ><span v-if="showShareLegend">折线：优惠占比</span
          ><span v-if="showShareLegend">占比 = 有优惠 ÷ 总账号</span
          ><span v-if="hiddenDataDays > 0">仅显示有账号的日期</span>
        </p>
      </div>
      <div v-if="activeKinds.length || showShareLegend" class="daily-legend" aria-label="图例">
        <span v-for="kind in activeKinds" :key="kind.key"
          ><i :style="{ background: kind.color }"></i>{{ kind.label }}</span
        >
        <span v-if="showShareLegend"><i class="is-line"></i>优惠占比</span>
      </div>
    </div>
    <div
      class="daily-combo-chart"
      :class="{ 'has-share': showShareLegend }"
      role="group"
      aria-label="每日账号数与优惠占比组合图"
    >
      <div class="daily-chart-axis daily-chart-axis--left" data-daily-axis>
        <span>账号数</span>
        <div aria-hidden="true">
          <span v-for="tick in axisTicks" :key="tick" data-daily-axis-tick>{{ displayCount(tick) }}</span>
        </div>
      </div>
      <div class="daily-chart-scroll">
        <div
          class="daily-quantity-plot"
          :style="{
            gridTemplateColumns: `repeat(${chartRows.length},minmax(80px,1fr))`,
            minWidth: `${chartRows.length * 80}px`,
          }"
        >
          <div class="daily-chart-grid" aria-hidden="true">
            <i v-for="tick in axisTicks" :key="tick"></i>
          </div>
          <div v-if="showShareLegend" class="daily-share-overlay" aria-hidden="true">
            <svg viewBox="0 0 100 100" preserveAspectRatio="none">
              <template v-for="(points, index) in lineSegments" :key="index">
                <polyline class="daily-share-line-halo" :points="points" vector-effect="non-scaling-stroke" />
                <polyline class="daily-share-line" :points="points" vector-effect="non-scaling-stroke" />
              </template>
            </svg>
            <i
              v-for="point in shareMarkers"
              :key="point.date"
              :data-daily-share-point="point.date"
              class="daily-share-dot"
              :style="{ left: `${point.left}%`, top: `${point.top}%` }"
              :title="`${point.date} 有优惠 ${shareLabel(point.share)}`"
            ></i>
          </div>
          <button
            v-for="(item, index) in chartRows"
            :key="item.row.date"
            type="button"
            class="daily-bar-column"
            :class="{ selected: item.row.date === selectedDate, 'is-empty': item.total === 0 }"
            :data-daily-bar="item.row.date"
            :aria-label="buildBarAria(item)"
            :title="buildBarAria(item)"
            :aria-pressed="item.row.date === selectedDate"
            :tabindex="item.row.date === selectedDate ? 0 : -1"
            @click="emit('select', item.row.date)"
            @focus="emit('select', item.row.date)"
            @keydown="moveDate($event, index)"
          >
            <span class="daily-bar-head">
              <strong data-daily-account-total>{{ displayCount(item.total) }}</strong>
              <em v-if="item.total === 0" class="is-empty">无账号</em>
              <em v-else-if="item.share !== null" data-daily-share-label>{{ shareLabel(item.share) }}</em>
              <em v-else class="is-pending">待确认</em>
            </span>
            <span class="daily-quantity-track" aria-hidden="true">
              <span
                v-if="item.segments.length"
                class="daily-stack"
                data-daily-quantity
                :style="{ height: `${barHeight(item.total)}%` }"
              >
                <i
                  v-for="segment in item.segments.filter((segment) => segment.count > 0)"
                  :key="segment.key"
                  :data-daily-segment="segment.key"
                  :style="{ height: `${segment.percent}%`, backgroundColor: segment.color }"
                ></i>
              </span>
              <span
                v-else
                class="daily-stack daily-stack--neutral"
                data-daily-quantity
                data-daily-neutral
                :style="{ height: `${barHeight(item.total)}%` }"
              ></span>
            </span>
            <span class="daily-date-label">{{ item.row.date.slice(5) }}</span>
          </button>
        </div>
      </div>
      <div v-if="showShareLegend" class="daily-chart-axis daily-chart-axis--right" data-daily-share-axis>
        <span>优惠占比</span>
        <div aria-hidden="true">
          <span v-for="tick in SHARE_TICKS" :key="tick">{{ tick }}%</span>
        </div>
      </div>
    </div>
    <p v-if="chartRows.length > 3" class="daily-scroll-hint">左右滑动查看全部日期</p>
  </div>
</template>

<style scoped src="./styles/dailyStatsChart.css"></style>
