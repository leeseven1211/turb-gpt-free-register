<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import { useDashboard } from './useDashboard';
import { useDashboardAlerts } from './useDashboardAlerts';
import { dashboardViewModel } from './dashboardViewModel';
import DashboardEmailCard from './DashboardEmailCard.vue';
import DashboardInventoryCards from './DashboardInventoryCards.vue';
import DashboardJobsCard from './DashboardJobsCard.vue';
import DailyRegistrationStats from './DailyRegistrationStats.vue';
import type { DashboardApi } from '../../api/dashboard';
import type { DashboardDeps, DailyRegistrationStatsState } from './contracts';

const props = defineProps<{ api: DashboardApi; deps: DashboardDeps }>();
const owner = useDashboard(props.api, props.deps);
const {
  data,
  caps,
  daily,
  dailyLoading,
  dailyError,
  dailyUpdatedAt,
  dailyRequestedRange,
  dailyDisplayedRange,
  dailyScopeCurrent,
  loading,
  error,
  hasData,
} = owner;
const mounted = ref(false);
onMounted(() => {
  mounted.value = true;
});

const view = computed(() => dashboardViewModel(data.value, caps.value));
const alerts = computed(() => view.value.alerts);
const { visibleAlerts, dismiss: dismissAlert } = useDashboardAlerts(alerts, hasData);

const go = (tab: string) => props.deps.onNavigate?.(tab);
const dailyState = computed<DailyRegistrationStatsState>(() => ({
  data: daily.value,
  loading: dailyLoading.value,
  error: dailyError.value,
  updatedAt: dailyUpdatedAt.value,
  requestedRange: dailyRequestedRange.value,
  displayedRange: dailyDisplayedRange.value,
  scopeCurrent: dailyScopeCurrent.value,
  load: owner.loadDaily,
}));

defineExpose({
  load: owner.load,
  setVisible: owner.setVisible,
  // 旧版入口保留为空操作，避免已缓存的页面脚本调用时报错。
  openCustomizer: () => {},
  closeCustomizer: () => {},
  resetLayout: () => {},
});
</script>

<template>
  <div class="ov-page" :class="{ 'is-mounted': mounted }">
    <div v-if="error" class="ov-error" role="alert">
      <div>
        <strong>总览加载失败</strong><span>{{ error }}</span>
      </div>
      <button type="button" @click="owner.load()">重试</button>
    </div>

    <section v-if="visibleAlerts.length" class="ov-alerts" aria-label="需要关注">
      <article
        v-for="item in visibleAlerts"
        :key="item.id"
        class="ov-alert"
        :class="`is-${item.tone}`"
        :data-overview-alert="item.id"
      >
        <span class="ov-alert-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <path d="M12 9v4" />
            <path d="M12 17h.01" />
            <path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z" />
          </svg>
        </span>
        <p>{{ item.text }}</p>
        <div class="ov-alert-actions">
          <button type="button" class="ov-alert-primary" @click="go(item.tab)">{{ item.label }}</button>
          <button
            type="button"
            class="ov-alert-dismiss"
            :data-overview-alert-dismiss="item.id"
            :aria-label="`忽略提醒：${item.text}`"
            @click="dismissAlert(item.id)"
          >
            忽略
          </button>
        </div>
      </article>
    </section>

    <section v-if="!data && loading" class="ov-skeleton-pulse" aria-label="正在读取总览">
      <i v-for="n in 6" :key="n"></i>
    </section>

    <nav v-if="data" class="ov-pulse" aria-label="服务脉搏">
      <button
        v-for="item in view.pulse"
        :key="item.id"
        type="button"
        class="ov-pulse-item"
        :class="[`is-${item.tone}`, { 'is-zero': item.value === '0' }]"
        :title="`${item.label} · ${item.hint}`"
        @click="go(item.tab)"
      >
        <span class="ov-pulse-top"><i aria-hidden="true"></i>{{ item.label }}</span>
        <span class="ov-pulse-badge"
          ><strong>{{ item.badge }}</strong></span
        >
      </button>
    </nav>

    <DailyRegistrationStats :state="dailyState" />

    <section v-if="!data && loading" class="ov-skeleton-grid" aria-hidden="true">
      <i v-for="n in 6" :key="n"></i>
    </section>

    <div v-if="data" class="ov-grid">
      <DashboardEmailCard v-bind="view.emailCard" @navigate="go" />

      <DashboardInventoryCards v-bind="view.inventoryCards" @navigate="go" />

      <DashboardJobsCard v-bind="view.jobsCard" @navigate="go" />
    </div>
  </div>
</template>

<style scoped src="./styles/dashboardPage.css"></style>
