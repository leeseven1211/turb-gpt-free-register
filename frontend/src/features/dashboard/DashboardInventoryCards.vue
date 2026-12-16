<script setup lang="ts">
import { fmt, num, pct } from './dashboardViewModel';
import { proxyLabel } from './useDashboard';
import type { DashboardViewModel } from './dashboardViewModel';

defineProps<DashboardViewModel['inventoryCards']>();
const emit = defineEmits<{ navigate: [tab: string] }>();
const go = (tab: string) => emit('navigate', tab);
</script>

<template>
  <article
    class="ov-card ov-card--accounts"
    data-overview-card="accounts"
    style="--accent: #5b5ce2; --accent-soft: #eeeefe"
  >
    <header class="ov-card-head">
      <div class="ov-card-title">
        <span class="ov-icon"
          ><svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
            <circle cx="9" cy="7" r="4" />
            <path d="M22 21v-2a4 4 0 0 0-3-3.9" /></svg
        ></span>
        <div>
          <h3>账号</h3>
          <p>账号资产</p>
        </div>
      </div>
      <button type="button" class="ov-link" data-overview-action="accounts" @click="go('accounts')">
        管理<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
      </button>
    </header>
    <div class="ov-figure">
      <strong>{{ fmt(accounts.active) }}</strong><span>活跃账号</span>
    </div>
    <div class="ov-split" aria-hidden="true">
      <i class="is-active" :style="{ width: pct(accounts.active, accounts.total) + '%' }"></i
      ><i class="is-idle" :style="{ width: pct(accounts.archived, accounts.total) + '%' }"></i>
    </div>
    <div class="ov-legend">
      <span><i style="background: #5b5ce2"></i>活跃 {{ fmt(accounts.active) }}</span
      ><span><i style="background: #d7dbe5"></i>归档 {{ fmt(accounts.archived) }}</span>
    </div>
    <div class="ov-mini-grid ov-mini-grid--2">
      <div>
        <span>账号总数</span><strong>{{ fmt(accounts.total) }}</strong>
      </div>
      <div>
        <span>Codex 就绪</span><strong>{{ fmt(accounts.codex_ready) }}</strong>
      </div>
    </div>
    <div class="ov-meter">
      <span>Codex 就绪率</span>
      <div class="ov-bar"><i :style="{ width: pct(accounts.codex_ready, accounts.active) + '%' }"></i></div>
      <strong>{{ pct(accounts.codex_ready, accounts.active) }}%</strong>
    </div>
  </article>

  <article
    class="ov-card ov-card--codex"
    data-overview-card="codex"
    style="--accent: #377dff; --accent-soft: #e9f1ff"
  >
    <header class="ov-card-head">
      <div class="ov-card-title">
        <span class="ov-icon"
          ><svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3" y="11" width="18" height="10" rx="2" />
            <path d="M7 11V7a5 5 0 0 1 10 0v4" /></svg
        ></span>
        <div>
          <h3>Codex</h3>
          <p>授权凭证</p>
        </div>
      </div>
      <button type="button" class="ov-link" data-overview-action="codex" @click="go('codex')">
        查看<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
      </button>
    </header>
    <div class="ov-figure">
      <strong>{{ fmt(codex.total) }}</strong><span>凭证总数</span>
      <em v-if="codexTone === 'warn'" class="ov-chip is-warn">待导出</em>
    </div>
    <div class="ov-bar-label">
      <span>导出进度</span><small>{{ fmt(codex.exported) }} / {{ fmt(codex.total) }}</small>
    </div>
    <div class="ov-bar ov-bar--thick"><i :style="{ width: pct(codex.exported, codex.total) + '%' }"></i></div>
    <div class="ov-mini-grid ov-mini-grid--2">
      <div>
        <span>已导出</span><strong class="is-ok">{{ fmt(codex.exported) }}</strong>
      </div>
      <div>
        <span>待导出</span
        ><strong :class="{ 'is-warn': num(codex.pending) > 0 }">{{ fmt(codex.pending) }}</strong>
      </div>
    </div>
    <p v-if="num(codex.total) > 0" class="ov-foot">
      导出率 {{ pct(codex.exported, codex.total) }}% ·
      {{ num(codex.pending) > 0 ? `待导出 ${fmt(codex.pending)} 个` : '已全部导出' }}
    </p>
    <p v-else class="ov-foot">暂无已记录的授权凭证</p>
  </article>

  <article
    class="ov-card ov-card--plans"
    data-overview-card="plans"
    style="--accent: #8b5cf6; --accent-soft: #f3edff"
  >
    <header class="ov-card-head">
      <div class="ov-card-title">
        <span class="ov-icon"
          ><svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 2 2 7l10 5 10-5-10-5Z" />
            <path d="m2 12 10 5 10-5" />
            <path d="m2 17 10 5 10-5" /></svg
        ></span>
        <div>
          <h3>套餐</h3>
          <p>账号套餐分布</p>
        </div>
      </div>
      <button type="button" class="ov-link" data-overview-action="plans" @click="go('accounts')">
        账号<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
      </button>
    </header>
    <template v-if="plans.length">
      <div class="ov-figure ov-figure--small">
        <strong>{{ fmt(plans.length) }}</strong><span>种套餐 · {{ fmt(planTotal) }} 个账号</span>
      </div>
      <ul class="ov-bars">
        <li
          v-for="plan in plans"
          :key="plan.key"
          :title="`${plan.label}：${fmt(plan.count)} 个（占 ${pct(plan.count, planTotal)}%）`"
        >
          <div class="ov-bar-label">
            <span>{{ plan.label }}</span><small
              >{{ fmt(plan.count) }} · {{ pct(plan.count, planTotal) }}%</small
            >
          </div>
          <div class="ov-bar">
            <i :style="{ width: Math.max(4, Math.round((plan.count / planMax) * 100)) + '%' }"></i>
          </div>
        </li>
      </ul>
    </template>
    <p v-else class="ov-empty">还没有可用的套餐数据。</p>
  </article>

  <article
    class="ov-card ov-card--proxy"
    data-overview-card="proxy"
    style="--accent: #0e9aa7; --accent-soft: #e6f6f7"
  >
    <header class="ov-card-head">
      <div class="ov-card-title">
        <span class="ov-icon"
          ><svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="12" cy="12" r="9" />
            <path d="M3 12h18" />
            <path d="M12 3c2.4 2.5 3.7 5.5 3.7 9s-1.3 6.5-3.7 9c-2.4-2.5-3.7-5.5-3.7-9S9.6 5.5 12 3Z" /></svg
        ></span>
        <div>
          <h3>代理</h3>
          <p>网络出口</p>
        </div>
      </div>
      <button type="button" class="ov-link" data-overview-action="proxy" @click="go('proxy-traffic')">
        查看<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6" /></svg>
      </button>
    </header>
    <div class="ov-figure">
      <strong>{{ fmt(proxy.active_leases) }}</strong><span>活跃出口</span>
      <em class="ov-chip" :class="{ 'is-idle': registrationProxyDisabled }">{{
        registrationProxyDisabled ? '未启用' : proxyLabel(proxy.platform)
      }}</em>
    </div>
    <ul v-if="leases.length" class="ov-lease-list">
      <li v-for="(lease, index) in leases" :key="index">
        <i aria-hidden="true"></i><span>{{ lease.endpoint || lease.exit_ip || '活跃出口' }}</span
        ><small>{{ lease.region || lease.provider || '' }}</small>
      </li>
    </ul>
    <p v-else class="ov-empty">
      {{
        registrationProxyDisabled
          ? `注册代理未启用，当前没有活跃租约（配置：${proxyLabel(proxy.platform)}）。`
          : `当前没有活跃的代理租约，新任务会走 ${proxyLabel(proxy.platform)}。`
      }}
    </p>
    <p v-if="leases.length" class="ov-foot">
      {{
        registrationProxyDisabled
          ? '注册代理未启用，已有租约仍保留'
          : `代理平台 ${proxyLabel(proxy.platform)}`
      }}<template v-if="remainingLeases"> · 另有 {{ remainingLeases }} 个活跃出口</template>
    </p>
  </article>
</template>

<style scoped src="./styles/dashboardCards.css"></style>
