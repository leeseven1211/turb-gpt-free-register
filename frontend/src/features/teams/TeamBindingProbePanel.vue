<script setup lang="ts">
import type { BindingProbeDTO, TeamDecimalId } from './contracts';

defineProps<{
  probe: BindingProbeDTO | null;
  probeLoading: boolean;
  probeError: string;
  probeStageSteps: readonly { key: string; label: string }[];
  stepClass: (index: number) => Record<string, boolean>;
  selectedAccountId: TeamDecimalId | null;
  isProbeRunning: boolean;
  submitting: boolean;
  isProbeExpired: boolean;
}>();

const emit = defineEmits<{
  startProbe: [];
}>();
</script>

<template>
  <!-- 第 2 步：绑定探测实时进度条 -->
  <section v-if="probe || probeLoading || probeError" class="tm-field">
    <span class="tm-field__label">2. 工作区核验进度</span>
    <div class="tm-probe-stepper" role="status" aria-live="polite">
      <div
        v-for="(step, index) in probeStageSteps"
        :key="step.key"
        class="tm-probe-step"
        :class="stepClass(index)"
      >
        <span class="tm-probe-step__dot">
          {{ stepClass(index)['is-done'] ? '✓' : index + 1 }}
        </span>
        <span>{{ step.label }}</span>
      </div>
    </div>

    <div v-if="probeError" class="tm-banner tm-banner--danger" role="alert">
      <div class="tm-banner__copy">
        <span>{{ probeError }}</span>
      </div>
      <button
        type="button"
        class="tm-btn tm-btn--sm"
        :disabled="!selectedAccountId || isProbeRunning || submitting"
        @click="emit('startProbe')"
      >
        重新探测
      </button>
    </div>
  </section>

  <!-- 过期提示 -->
  <div
    v-if="probe && probe.status === 'success' && isProbeExpired"
    class="tm-banner tm-banner--warning"
    role="alert"
  >
    <div class="tm-banner__copy">
      <span>核验结果已过期，请重新探测后继续确认绑定。</span>
    </div>
    <button
      type="button"
      class="tm-btn tm-btn--sm"
      :disabled="!selectedAccountId || isProbeRunning || submitting"
      @click="emit('startProbe')"
    >
      重新探测
    </button>
  </div>
</template>
