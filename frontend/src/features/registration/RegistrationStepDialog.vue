<script setup lang="ts">
import { ref } from 'vue';
import { useNativeDialog } from '../../shared/useNativeDialog';
import StepEvidence from '../tasks/detail/StepEvidence.vue';
import { phaseState } from '../tasks/detail/flowPresentation';
import { stepLabel, stepState, type Step } from '../tasks/detail/model';
import { formatPauseSummary } from './registrationProgressPresentation';

const props = defineProps<{
  step: Step | undefined;
  steps: Step[];
  active: boolean;
}>();

const emit = defineEmits<{ close: [] }>();
const dialog = ref<HTMLDialogElement>();

useNativeDialog(
  dialog,
  () => Boolean(props.step) && props.active,
  () => props.active,
);

function stepDialogBackdrop(event: MouseEvent) {
  const el = dialog.value;
  if (!el || event.target !== el) return;
  const box = el.getBoundingClientRect();
  if (
    event.clientX < box.left ||
    event.clientX > box.right ||
    event.clientY < box.top ||
    event.clientY > box.bottom
  )
    emit('close');
}
</script>

<template>
  <dialog
    ref="dialog"
    class="registration-dialog registration-step-dialog"
    aria-label="注册步骤关系与证据"
    @cancel.prevent="emit('close')"
    @close="emit('close')"
    @click="stepDialogBackdrop"
  >
    <header>
      <div class="registration-dialog-title">
        <h3>{{ step ? stepLabel(step) : '步骤详情' }}</h3>
        <span v-if="step" class="registration-dialog-pill" :data-tone="stepState(step)">{{
          phaseState(step)
        }}</span>
      </div>
      <button type="button" class="ui-button registration-dialog-close" @click="emit('close')">关闭</button>
    </header>
    <div class="registration-dialog-body">
      <p v-if="step && formatPauseSummary(step)" class="registration-dialog-pause">
        {{ formatPauseSummary(step) }}
      </p>
      <StepEvidence v-if="step" :step="step" :siblings="steps" />
    </div>
  </dialog>
</template>
