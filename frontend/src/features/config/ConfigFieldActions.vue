<script setup lang="ts">
import {computed} from 'vue';
import type {ConfigActions, ConfigActionName} from './configActions';

const props = defineProps<{actions: ConfigActions; fieldKey: string}>();
const mapping: Record<string, {name: ConfigActionName; label: string; accessibleLabel: string; loadingLabel?: string; feedback?: boolean; run: () => Promise<void>}> = {
  SALES_LIANDONG_TOKEN: {
    name: 'liandongBrowserToken',
    label: '从浏览器获取',
    accessibleLabel: '从 Chrome 获取链动小铺 Token',
    loadingLabel: '获取中…',
    feedback: true,
    run: () => props.actions.getLiandongBrowserToken(),
  },
  EXTRACT_LINK_HUANGUANG_CDK: {
    name: 'huanguangExtraction',
    label: '查询剩余次数',
    accessibleLabel: '查询幻光提链 CDK 剩余次数',
    run: () => props.actions.queryHuanguangQuota('extraction'),
  },
  EXTRACT_LINK_HUANGUANG_PAYMENT_CDK: {
    name: 'huanguangPayment',
    label: '查询剩余次数',
    accessibleLabel: '查询幻光支付扫码 CDK 剩余次数',
    run: () => props.actions.queryHuanguangQuota('payment'),
  },
  EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY: {
    name: 'huanguangXxsyun',
    label: '查询剩余次数',
    accessibleLabel: '查询幻光 XXSYUN API Key 剩余次数',
    run: () => props.actions.queryHuanguangXxsyun(),
  },
  EXTRACT_LINK_PAYMENT_XXSYUN_API_KEY: {
    name: 'xxsyunBalance',
    label: '查询积分',
    accessibleLabel: '查询独立支付 XXSYUN 积分',
    run: () => props.actions.queryXxsyunBalance(),
  },
};
const action = computed(() => mapping[props.fieldKey]);
const state = computed(() => (action.value ? props.actions.states[action.value.name] : null));
</script>

<template>
  <div v-if="action && state" class="config-field-actions" :aria-busy="state.loading || state.posting">
    <button
      type="button"
      class="btn"
      :aria-label="action.accessibleLabel"
      :aria-describedby="action.feedback && state.text ? `config-field-action-${fieldKey}-feedback` : undefined"
      :disabled="state.loading || state.posting"
      :data-config-field-action="fieldKey"
      @click="action.run()"
    >
      {{ state.loading || state.posting ? action.loadingLabel || '正在查询…' : action.label }}
    </button>
    <p
      v-if="action.feedback && state.text"
      :id="`config-field-action-${fieldKey}-feedback`"
      class="config-field-action-feedback"
      :class="state.error ? 'config-vue-error' : 'hint'"
      :role="state.error ? 'alert' : 'status'"
    >{{ state.text }}</p>
  </div>
</template>

<style scoped>
.config-field-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}

button {
  min-height: 32px;
}

.config-field-action-feedback {
  flex-basis: 100%;
  margin: 0;
}
</style>
