<script setup lang="ts">
import { fmt, num } from './dashboardViewModel';
import type { DashboardViewModel } from './dashboardViewModel';

defineProps<DashboardViewModel['jobsCard']>();
const emit = defineEmits<{ navigate: [tab: string] }>();
const go = (tab: string) => emit('navigate', tab);
</script>

<template>
  <article
    class="ov-card ov-card--jobs"
    data-overview-card="jobs"
    :style="
      activeJobs > 0
        ? '--accent: #5b5ce2; --accent-soft: #eef0ff'
        : '--accent: #475569; --accent-soft: #eef1f5'
    "
  >
    <header class="ov-card-head">
      <div class="ov-card-title">
        <span class="ov-icon"
          ><svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M9 5h11" />
            <path d="M9 12h11" />
            <path d="M9 19h11" />
            <circle cx="4" cy="5" r="1" />
            <circle cx="4" cy="12" r="1" />
            <circle cx="4" cy="19" r="1" /></svg
        ></span>
        <div>
          <h3>任务</h3>
          <p>注册流水线与队列</p>
        </div>
      </div>
      <button type="button" class="ov-link" data-overview-action="jobs" @click="go('tasks')">
        任务中心<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
      </button>
    </header>

    <div class="ov-figure">
      <strong>{{ fmt(activeJobs) }}</strong><span>活跃任务</span>
      <em class="ov-chip" :class="`is-${jobTone}`">{{ jobChip }}</em>
    </div>

    <div class="ov-queue-pills">
      <div class="ov-queue-pill" :class="{ 'is-active': num(jobCounts.running) > 0 }">
        <span>运行中</span><strong>{{ fmt(jobCounts.running) }}</strong>
      </div>
      <div class="ov-queue-pill" :class="{ 'is-warn': num(jobCounts.pending) > 0 }">
        <span>待处理</span><strong>{{ fmt(jobCounts.pending) }}</strong>
      </div>
      <div class="ov-queue-pill" :class="{ 'is-danger': num(jobCounts.stopping) > 0 }">
        <span>停止中</span><strong>{{ fmt(jobCounts.stopping) }}</strong>
      </div>
    </div>

    <section class="ov-task-section">
      <div class="ov-subhead">
        <span>今日结果</span><small>{{ jobs.today }}</small>
      </div>
      <div class="ov-mini-grid ov-mini-grid--3">
        <div>
          <span>成功</span><strong class="is-ok">{{ fmt(todayCounts.success) }}</strong>
        </div>
        <div>
          <span>部分成功</span><strong class="is-warn">{{ fmt(todayCounts.partial_success) }}</strong>
        </div>
        <div>
          <span>失败</span><strong class="is-danger">{{ fmt(todayCounts.failed) }}</strong>
        </div>
      </div>
    </section>

    <section class="ov-task-section">
      <div class="ov-subhead">
        <span>累计分布</span><small>共 {{ fmt(jobs.total) }} 个任务</small>
      </div>
      <div v-if="cumulative.length" class="ov-stack" aria-hidden="true">
        <i
          v-for="item in cumulative"
          :key="item.key"
          :style="{
            width: (item.value / Math.max(1, cumulativeTotal)) * 100 + '%',
            background: item.color,
          }"
        ></i>
      </div>
      <div v-else class="ov-stack ov-stack--empty" aria-hidden="true"></div>
      <div class="ov-stack-legend">
        <span v-for="item in cumulative" :key="item.key"
          ><i :style="{ background: item.color }"></i>{{ item.label }} {{ fmt(item.value) }}</span
        >
        <span v-if="!cumulative.length" class="ov-stack-empty-text">暂无累计结果</span>
      </div>
    </section>

    <p v-if="registrationDisabled" class="ov-foot">注册功能未启用，历史任务仍可查看。</p>
  </article>
</template>

<style scoped src="./styles/dashboardCards.css"></style>
