<script setup lang="ts">
import type { BulkOperation } from './contracts';

defineProps<{
  operations: BulkOperation[];
  selectedKey: string;
  availabilityWarning: string;
  disabled: boolean;
}>();

const emit = defineEmits<{
  select: [key: string];
}>();

const descriptions: Record<string, string> = {
  plan_check: '套餐与优惠',
  token_refresh: '获取最新访问令牌',
  password_setup: '补充登录密码',
  twofa_setup: '启用验证器',
  codex_retry: '获取授权凭证',
  account_completion: '完成已配置的项目',
};

const paths: Record<string, string> = {
  plan_check: 'M4 5h16v14H4z M4 10h16 M8 14h3',
  token_refresh: 'M20 7v5h-5 M4 17v-5h5 M6 8a7 7 0 0 1 12-2l2 2 M4 16l2 2a7 7 0 0 0 12-2',
  password_setup: 'M8 11V7a4 4 0 0 1 8 0v4 M6 11h12v10H6z M12 15v2',
  twofa_setup: 'M12 3l8 4v5c0 5-8 9-8 9s-8-4-8-9V7z M8 12l3 3 5-6',
  codex_retry: 'M8 7l-5 5 5 5 M16 7l5 5-5 5 M14 4l-4 16',
  account_completion: 'M9 5h11 M9 12h11 M9 19h11 M3 5h1 M3 12h1 M3 19h1',
};
</script>
<template>
  <section class="bulk-card bulk-create-card">
    <div class="bulk-step-head">
      <span class="bulk-step-no">1</span>
      <div>
        <h3>选择操作</h3>
        <p class="bulk-section-note">确定本次要对目标账号执行的任务类型</p>
      </div>
    </div>
    <div class="bulk-operation-grid" role="radiogroup" aria-label="批量操作">
      <label
        v-for="item in operations"
        :key="item.key"
        class="bulk-operation"
        :class="{ 'is-unavailable': item.availability?.available === false }"
        :title="item.availability?.available === false ? item.availability.reason || '当前不可用' : ''"
      >
        <input
          type="radio"
          name="operation_key"
          :value="item.key"
          :checked="selectedKey === item.key"
          :disabled="disabled"
          required
          @change="emit('select', item.key)"
        />
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.6"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path :d="paths[item.key] || paths.account_completion" />
        </svg>
        <span class="bulk-operation-copy">
          <strong>{{ item.label || item.key }}</strong>
          <small>{{ descriptions[item.key] || '批量账号操作' }}</small>
        </span>
        <span v-if="item.availability?.available === false" class="bulk-operation-state">不可用</span>
        <span v-else class="bulk-operation-check" aria-hidden="true">✓</span>
      </label>
    </div>
    <p
      v-if="availabilityWarning"
      class="bulk-error bulk-operation-warning"
      data-bulk-operation-warning
      role="status"
    >
      {{ availabilityWarning }}
    </p>
  </section>
</template>
