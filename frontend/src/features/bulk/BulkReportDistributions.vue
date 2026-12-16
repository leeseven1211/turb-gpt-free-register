<script setup lang="ts">
import { computed } from 'vue';
import type { BulkRecord } from './contracts';
import { number, numeric, offerName, planName, railWidth, rows } from './bulkReportPresentation';

const props = defineProps<{
  offers: BulkRecord;
  planRows: BulkRecord[];
}>();

const offerRows = computed(() =>
  rows(props.offers.by_plan).sort(
    (a, b) =>
      (numeric(b.accounts) || 0) - (numeric(a.accounts) || 0) ||
      planName(a.plan).localeCompare(planName(b.plan)),
  ),
);
const maxPlans = computed(() => Math.max(0, ...props.planRows.map((row) => numeric(row.accounts) || 0)));
const maxOffers = computed(() => Math.max(0, ...offerRows.value.map((row) => numeric(row.accounts) || 0)));

const offerTotals = [
  ['有优惠账号', 'with_offer_accounts', '多个国家只算一个账号'],
  ['确认无优惠', 'confirmed_no_offer_accounts', '完整查询成功且无优惠'],
  ['优惠待确认', 'unknown_accounts', '含待完成、未执行或缺少结果'],
] as const;
</script>
<template>
  <div class="bulk-report-distributions">
    <section class="bulk-report-card bulk-report-offers" aria-label="优惠结果">
      <div class="bulk-report-section-head">
        <div>
          <h4>优惠结果</h4>
          <p>统计本次查到的可用优惠，按账号去重</p>
        </div>
      </div>
      <dl class="bulk-report-offer-totals">
        <div
          v-for="[title, key, note] in offerTotals"
          :key="key"
          class="bulk-report-metric"
          :class="{ 'is-accent': key === 'with_offer_accounts' }"
        >
          <dt>{{ title }}</dt>
          <dd>{{ number(offers[key]) }}<span>个</span></dd>
          <small>{{ note }}</small>
        </div>
      </dl>
      <div class="bulk-report-offer-list">
        <div v-for="row in offerRows" :key="String(row.plan)" class="bulk-report-offer-row">
          <div class="bulk-report-offer-line">
            <strong>{{ planName(row.plan) }}</strong><span
              ><b>{{ number(row.accounts) }}</b> 个账号</span
            >
          </div>
          <span class="bulk-report-rail" aria-hidden="true"
            ><span :style="{ width: railWidth(row.accounts, maxOffers) }"></span
          ></span>
          <dl class="bulk-report-kind-list">
            <div v-for="kind in rows(row.kinds)" :key="String(kind.kind)">
              <dt>{{ offerName(kind.kind) }}</dt>
              <dd>{{ number(kind.accounts) }}<span>个</span></dd>
            </div>
          </dl>
        </div>
        <p v-if="!offerRows.length" class="bulk-report-empty">
          {{ numeric(offers.with_offer_accounts) === 0 ? '本次尚未查到可用优惠。' : '暂无优惠套餐明细。' }}
        </p>
      </div>
      <p class="bulk-report-note">同一账号可符合多个套餐或优惠，分项数量可能重叠。</p>
    </section>
    <section class="bulk-report-card bulk-report-plans" aria-label="当前订阅套餐">
      <div class="bulk-report-section-head">
        <div>
          <h4>当前订阅套餐</h4>
          <p>本次查询确认的套餐状态</p>
        </div>
      </div>
      <dl class="bulk-report-plan-list">
        <div
          v-for="row in planRows"
          :key="String(row.plan)"
          :class="{ 'is-unknown': row.plan === 'unknown' }"
        >
          <dt>{{ planName(row.plan) }}</dt>
          <dd>
            <span>{{ number(row.accounts) }}<small>个</small></span
            ><span class="bulk-report-rail" :class="{ 'is-muted': row.plan === 'unknown' }" aria-hidden="true"
              ><span :style="{ width: railWidth(row.accounts, maxPlans) }"></span
            ></span>
          </dd>
        </div>
        <div v-if="!planRows.length" class="bulk-report-empty">暂无套餐结果。</div>
      </dl>
      <p class="bulk-report-note">“尚未确认”包含待完成、失败或缺少套餐记录的账号。</p>
    </section>
  </div>
</template>
