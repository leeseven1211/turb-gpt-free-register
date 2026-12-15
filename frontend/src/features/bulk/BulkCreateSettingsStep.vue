<script setup lang="ts">
defineProps<{
  availabilityWarning: string;
  name: string;
  maxConcurrency: number;
  concurrencyMax: number;
  disabled: boolean;
  errorField: string;
}>();

const emit = defineEmits<{
  updateField: [key: 'name' | 'max_concurrency', value: string];
}>();

function value(event: Event) {
  return (event.target as HTMLInputElement).value;
}
</script>
<template>
  <section class="bulk-card bulk-create-card">
    <div class="bulk-step-head">
      <span class="bulk-step-no">2</span>
      <div><h3>批次设置</h3></div>
    </div>
    <p v-if="availabilityWarning" class="bulk-error bulk-operation-warning" data-bulk-operation-warning>
      {{ availabilityWarning }}
    </p>
    <div class="bulk-batch-fields">
      <label class="bulk-field bulk-name-field"
        >批次名称<input
          name="name"
          maxlength="120"
          :value="name"
          placeholder="留空自动命名"
          :disabled="disabled"
          :aria-invalid="errorField === 'name' || undefined"
          :aria-describedby="errorField === 'name' ? 'bulkCreateError' : undefined"
          @input="emit('updateField', 'name', value($event))"
      /></label>
      <label class="bulk-field"
        >本批并发上限<input
          name="max_concurrency"
          type="number"
          min="1"
          :max="concurrencyMax"
          step="1"
          :value="maxConcurrency"
          required
          :disabled="disabled"
          :aria-invalid="errorField === 'max_concurrency' || undefined"
          :aria-describedby="errorField === 'max_concurrency' ? 'bulkCreateError' : undefined"
          @input="emit('updateField', 'max_concurrency', value($event))"
      /></label>
    </div>
  </section>
</template>
