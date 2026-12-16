<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  name: string;
  maxConcurrency: number;
  concurrencyMax: number;
  disabled: boolean;
  errorField: string;
}>();

const emit = defineEmits<{
  updateField: [key: 'name' | 'max_concurrency', value: string];
}>();

const presets = computed(() => [5, 10, 20, 50].filter((n) => n <= props.concurrencyMax));

function value(event: Event) {
  return (event.target as HTMLInputElement).value;
}
</script>
<template>
  <section class="bulk-card bulk-create-card">
    <div class="bulk-step-head">
      <span class="bulk-step-no">3</span>
      <div>
        <h3>批次设置</h3>
        <p class="bulk-section-note">均可选，默认自动命名并按推荐并发执行</p>
      </div>
    </div>
    <div class="bulk-batch-fields">
      <label class="bulk-field bulk-name-field">
        批次名称
        <input
          name="name"
          maxlength="120"
          :value="name"
          placeholder="留空自动命名"
          :disabled="disabled"
          :aria-invalid="errorField === 'name' || undefined"
          :aria-describedby="errorField === 'name' ? 'bulkCreateError' : undefined"
          @input="emit('updateField', 'name', value($event))"
        />
      </label>
      <div class="bulk-concurrency-wrap">
        <label class="bulk-field">
          本批并发上限（1–{{ concurrencyMax }}）
          <input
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
          />
        </label>
        <div v-if="presets.length" class="bulk-concurrency-presets" role="group" aria-label="快捷并发预设">
          <button
            v-for="preset in presets"
            :key="preset"
            type="button"
            class="bulk-preset-btn"
            :class="{ 'is-active': Number(maxConcurrency) === preset }"
            :disabled="disabled"
            @click="emit('updateField', 'max_concurrency', String(preset))"
          >
            {{ preset }} 并发
          </button>
        </div>
      </div>
    </div>
  </section>
</template>
