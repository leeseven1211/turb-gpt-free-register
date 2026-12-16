<script setup lang="ts">
export interface BulkKpiCard {
  key: string;
  label: string;
  value: number | null;
  display: string;
  unit: string;
  tone: string;
  detail: string;
  filterState?: '' | 'active' | 'ended';
}

const props = defineProps<{
  kpis: BulkKpiCard[];
  resultSegments: { key: string; label: string; value: number; width: string }[];
  activeState: string;
}>();

const emit = defineEmits<{ selectState: [state: '' | 'active' | 'ended'] }>();

function selected(filterState: '' | 'active' | 'ended') {
  return filterState === '' ? !props.activeState : props.activeState === filterState;
}
</script>
<template>
  <div
    v-if="kpis.length"
    class="bl-kpis"
    :style="{ '--bl-kpi-count': kpis.length }"
    aria-label="当前筛选范围的全部批次统计"
    title="统计覆盖当前筛选范围的全部批次；点击批次统计卡可快速切换状态筛选。"
  >
    <component
      :is="kpi.filterState !== undefined ? 'button' : 'div'"
      v-for="kpi in kpis"
      :key="kpi.key"
      :type="kpi.filterState !== undefined ? 'button' : undefined"
      class="bl-kpi"
      :class="[
        `is-${kpi.tone}`,
        kpi.filterState !== undefined ? 'is-interactive' : '',
        kpi.filterState !== undefined && selected(kpi.filterState) ? 'is-selected' : '',
      ]"
      :aria-pressed="kpi.filterState !== undefined ? selected(kpi.filterState) : undefined"
      :data-bulk-stat="kpi.key"
      :title="
        kpi.key === 'success_rate'
          ? '成功率 = 成功 ÷（成功 + 部分成功 + 失败），不含待执行、取消和未执行。'
          : kpi.filterState !== undefined
            ? '点击按此状态筛选批次列表'
            : undefined
      "
      @click="kpi.filterState !== undefined ? emit('selectState', kpi.filterState) : undefined"
    >
      <span>{{ kpi.label }}</span>
      <div class="bl-kpi-value">
        <strong :title="kpi.display"
          >{{ kpi.display }}<small v-if="kpi.value !== null">{{ kpi.unit }}</small></strong
        >
        <span v-if="kpi.detail" class="bl-kpi-detail" :title="kpi.detail">{{ kpi.detail }}</span>
      </div>
      <span
        v-if="kpi.key === 'success_rate' && resultSegments.length"
        class="bl-kpi-rail"
        role="img"
        :aria-label="resultSegments.map((item) => `${item.label} ${item.value}`).join('，')"
        ><i
          v-for="segment in resultSegments"
          :key="segment.key"
          :class="`is-${segment.key}`"
          :style="{ width: segment.width }"
          aria-hidden="true"
        ></i
      ></span>
    </component>
  </div>
</template>
