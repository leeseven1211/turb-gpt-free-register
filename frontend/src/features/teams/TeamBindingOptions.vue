<script setup lang="ts">
import { computed } from 'vue';
import type { BindingProbeDTO, BindingProbeWorkspaceDTO } from './contracts';

const props = defineProps<{
  isChangeManager: boolean;
  probe: BindingProbeDTO | null;
  selectedWorkspace: BindingProbeWorkspaceDTO | null;
  displayNameInput: string;
  plannedLimitInput: string;
  submitting: boolean;
}>();

const emit = defineEmits<{
  'update:displayNameInput': [value: string];
  'update:plannedLimitInput': [value: string];
}>();

const displayNameInput = computed({
  get: () => props.displayNameInput,
  set: (value: string) => emit('update:displayNameInput', value),
});

const plannedLimitInput = computed({
  get: () => props.plannedLimitInput,
  set: (value: string) => emit('update:plannedLimitInput', value),
});
</script>

<template>
  <!-- 第 4 步：仅绑定模式填写别名与人数上限 -->
  <section
    v-if="!isChangeManager && probe && probe.status === 'success' && selectedWorkspace"
    class="tm-field"
  >
    <span class="tm-field__label">4. 本地显示与席位上限设置（可选）</span>

    <div
      v-if="selectedWorkspace.purchased_seats === null"
      class="tm-banner tm-banner--warning"
    >
      <div class="tm-banner__copy">
        远端未返回已购席位数（未返回），强烈建议现在设置「本地计划人数上限」（含管理母号），否则后续拉人前必须先补设。
      </div>
    </div>

    <div class="tm-form-grid">
      <label class="tm-field">
        <span class="tm-field__label">本地显示别名（display_name）</span>
        <input
          v-model="displayNameInput"
          type="text"
          maxlength="120"
          :placeholder="selectedWorkspace.name || '留空则使用远端工作区名称'"
          :disabled="submitting"
        />
        <span class="tm-field__hint">留空将展示远端工作区名称，最多 120 字符。</span>
      </label>

      <label class="tm-field">
        <span class="tm-field__label">本地计划人数上限（planned_member_limit）</span>
        <input
          v-model="plannedLimitInput"
          type="text"
          inputmode="numeric"
          placeholder="正整数（含母号），留空不设上限"
          :disabled="submitting"
        />
        <span class="tm-field__hint">
          默认策略仅使用已购剩余席位；同时设置时取两者较小值。
        </span>
      </label>
    </div>
  </section>
</template>
