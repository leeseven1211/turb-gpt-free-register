<script setup lang="ts">
import { computed } from 'vue';
import type { JoinPreviewResponse } from './contracts';

const props = defineProps<{
  preview: JoinPreviewResponse;
  meterToneClass: string;
  meterOccupiedPercent: number;
  meterAddedPercent: number;
  remainingAfterSubmit: number | null;
  needsCapacityWait: boolean;
  inlineLimitInput: string;
  savingLimit: boolean;
  limitError: string;
  formatNullableCount: (value: number | null | undefined, nullText?: string, suffix?: string) => string;
  teamCapacityBasisLabel: (basis?: string | null) => string;
  teamReasonLabel: (code?: string | null) => string;
}>();

const emit = defineEmits<{
  'update:inlineLimitInput': [value: string];
  saveInlinePlannedLimit: [];
}>();

const inlineLimitInputModel = computed({
  get: () => props.inlineLimitInput,
  set: (value: string) => emit('update:inlineLimitInput', value),
});
</script>

<template>
  <!-- 席位与超限安全核对条 -->
  <section class="tm-seat-meter" :class="meterToneClass">
    <div class="tm-seat-meter__head">
      <span class="tm-seat-meter__title"> 席位与人数上限核对 </span>
      <span class="tm-badge tm-badge--neutral">
        依据：{{ teamCapacityBasisLabel(preview.capacity.basis) }}
      </span>
    </div>

    <div class="tm-seat-meter__track" aria-hidden="true">
      <div class="tm-seat-meter__fill" :style="{ width: `${meterOccupiedPercent}%` }" />
      <div class="tm-seat-meter__fill--added" :style="{ width: `${meterAddedPercent}%` }" />
    </div>

    <div class="tm-seat-meter__foot" style="flex-wrap: wrap">
      <span>
        已购席位：<strong>{{
          formatNullableCount(preview.capacity.purchased_seats, '未返回', ' 席')
        }}</strong>
        · 本地计划上限：<strong>{{
          preview.capacity.planned_member_limit !== null &&
          preview.capacity.planned_member_limit !== undefined
            ? `${preview.capacity.planned_member_limit} 人`
            : '未设置'
        }}</strong>
      </span>
      <span>
        当前占用：<strong>{{ formatNullableCount(preview.capacity.occupied_count, '待同步', ' 席') }}</strong>
        · 本次新增占席：<strong>{{
          formatNullableCount(preview.capacity.additional_required, '待同步', ' 席')
        }}</strong>
        · 提交后剩余：<strong>{{ formatNullableCount(remainingAfterSubmit, '待同步', ' 席') }}</strong>
      </span>
    </div>
  </section>

  <!-- 关键安全交互：未返回已购席位且未设本地上限时，内联补设 -->
  <div
    v-if="preview.capacity.blocking_reason_code === 'team_limit_required'"
    class="tm-banner tm-banner--warning"
    style="flex-direction: column; align-items: stretch"
    role="alert"
  >
    <div class="tm-banner__copy">
      <strong>需先设置本地计划人数上限：</strong>
      <span>远端未返回已购席位，且当前未配置本地人数上限（含母号），无法直接发起拉人。</span>
    </div>
    <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap">
      <input
        v-model="inlineLimitInputModel"
        type="text"
        inputmode="numeric"
        placeholder="输入正整数人数上限（含母号）"
        aria-label="本地计划人数上限"
        style="
          flex: 1 1 200px;
          min-height: 32px;
          padding: 4px 10px;
          border: 1px solid var(--ui-color-border-strong);
          border-radius: 6px;
          background: var(--ui-color-surface);
        "
        :disabled="savingLimit"
      />
      <button
        type="button"
        class="tm-btn tm-btn--primary tm-btn--sm"
        :disabled="savingLimit"
        @click="emit('saveInlinePlannedLimit')"
      >
        {{ savingLimit ? '保存核算中…' : '设置本地计划人数上限并重新核算' }}
      </button>
    </div>
    <span v-if="limitError" style="color: var(--ui-color-danger, #b91c1c); font-size: 12px">
      {{ limitError }}
    </span>
  </div>

  <div
    v-else-if="!preview.capacity.can_submit && preview.capacity.blocking_reason_code"
    class="tm-banner tm-banner--danger"
    role="alert"
  >
    <div class="tm-banner__copy">
      {{ teamReasonLabel(preview.capacity.blocking_reason_code) }}
    </div>
  </div>

  <div v-if="needsCapacityWait" class="tm-banner tm-banner--warning" role="status">
    <div class="tm-banner__copy">请求受理后将等待可用席位，不会超额增购。</div>
  </div>

  <div v-if="preview.requires_sync" class="tm-banner tm-banner--info">
    <div class="tm-banner__copy">
      将在后台自动先执行一次工作区同步与席位预检，确认远端最新席位后再发出新邀请。
    </div>
  </div>
</template>
