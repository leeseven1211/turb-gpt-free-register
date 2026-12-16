<script setup lang="ts">
import { fmt, num, pct } from './dashboardViewModel';
import type { DashboardViewModel } from './dashboardViewModel';

defineProps<DashboardViewModel['emailCard']>();
const emit = defineEmits<{ navigate: [tab: string] }>();
const go = (tab: string) => emit('navigate', tab);
</script>

<template>
  <article
    class="ov-card ov-card--email"
    data-overview-card="email"
    style="--accent: #1f9d75; --accent-soft: #e7f6f0"
  >
    <header class="ov-card-head">
      <div class="ov-card-title">
        <span class="ov-icon"
          ><svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3" y="5" width="18" height="14" rx="2" />
            <path d="m3 7 9 6 9-6" /></svg
        ></span>
        <div>
          <h3>邮箱池</h3>
          <p>本地库存与来源</p>
        </div>
      </div>
      <button type="button" class="ov-link" data-overview-action="email" @click="go('outlook')">
        管理<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
      </button>
    </header>
    <div class="ov-figure">
      <strong :class="{ 'is-danger': emailTone === 'warn' || emailTone === 'danger' }">{{
        emailNumber
      }}</strong><span>可用</span>
      <em v-if="emailTone !== 'ok'" class="ov-chip" :class="`is-${emailTone}`">{{ emailChip }}</em>
    </div>
    <div class="ov-mini-grid ov-mini-grid--3">
      <div>
        <span>邮箱总量</span><strong>{{ fmt(emailTotal) }}</strong>
      </div>
      <div>
        <span>已使用</span><strong>{{ fmt(emailUsed) }}</strong>
      </div>
      <div>
        <span>停用 / 失败</span><strong>{{ fmt(emailBroken) }}</strong>
      </div>
    </div>
    <ul v-if="emailSources.length" class="ov-bars">
      <li v-for="source in emailSources" :key="source.source">
        <div class="ov-bar-label">
          <span>{{ source.label }}</span><small
            :class="{ 'is-spent': num(source.available) === 0 && num(source.total) > 0 }"
            >{{ num(source.available) === 0 ? '已用尽' : `可用 ${fmt(source.available)}` }} /
            {{ fmt(source.total) }}</small
          >
        </div>
        <div class="ov-bar" :class="{ 'is-spent': num(source.available) === 0 && num(source.total) > 0 }">
          <i :style="{ width: pct(source.available, source.total) + '%' }"></i>
        </div>
      </li>
    </ul>
    <p v-else class="ov-empty">还没有可统计的邮箱库存。</p>
    <p v-if="emailIdle" class="ov-foot">另有 {{ emailIdle }} 个来源暂无库存 · 仅统计本地库存</p>
    <p v-else class="ov-foot">仅统计本地库存，用完后需手动导入</p>
  </article>
</template>

<style scoped src="./styles/dashboardCards.css"></style>
