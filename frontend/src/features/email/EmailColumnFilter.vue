<script setup lang="ts">
import FilterRadio from '../../components/FilterRadio.vue';
import { computed, ref, watch } from 'vue';
import FilterPopover from '../../components/FilterPopover.vue';
const props = defineProps<{
  label: string;
  value: string;
  active: boolean;
  type?: 'text' | 'date';
  emptyValue?: string;
  options?: { value: string; label: string; count?: number }[];
}>();
const emit = defineEmits<{ change: [string] }>();
const open = ref(false);
watch(
  () => props.active,
  (value) => {
    if (!value) open.value = false;
  },
);
const applied = computed(() => props.value !== (props.emptyValue || ''));
const visibleOptions = computed(() =>
  (props.options || []).filter(
    (option) => option.count === undefined || option.count > 0 || option.value === props.value,
  ),
);
let composing = false;
function compositionEnd(event: CompositionEvent) {
  composing = false;
  emit('change', (event.target as HTMLInputElement).value);
}
function textInput(event: Event) {
  if (!composing) emit('change', (event.target as HTMLInputElement).value);
}
function clear() {
  emit('change', props.emptyValue || '');
  open.value = false;
}
</script>
<template>
  <FilterPopover :label="label" :active="applied" :summary="value" :open="open" @update:open="open = $event">
    <div v-if="options" class="em-filter-field">
      {{ label }}
      <div class="list-filter-options" role="radiogroup" :aria-label="label">
        <FilterRadio
          :name="`filter-${label}`"
          :value="emptyValue || ''"
          label="全部"
          :checked="!value || value === (emptyValue || '')"
          @change="emit('change', $event)"
          @done="open = false"
        />
        <FilterRadio
          v-for="option in visibleOptions"
          :key="option.value"
          :name="`filter-${label}`"
          :value="option.value"
          :label="option.label"
          :count="option.count"
          :checked="value === option.value"
          @change="emit('change', $event)"
          @done="open = false"
        />
      </div>
    </div>
    <label v-else class="em-filter-field"
      >{{ label }}
      <input
        :aria-label="label"
        :type="type === 'date' ? 'date' : 'search'"
        :multiple="false"
        :value="value"
        @compositionstart="composing = true"
        @compositionend="compositionEnd"
        @input="textInput"
        @keydown.enter.prevent="open = false"
      />
    </label>
    <div class="list-filter-actions">
      <button type="button" :disabled="!applied" @click="clear">清除此列</button
      ><button type="button" class="list-filter-primary" @click="open = false">完成</button>
    </div>
  </FilterPopover>
</template>
