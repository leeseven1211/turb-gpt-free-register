<script setup lang="ts">
const props = defineProps<{
  name: string;
  value: string;
  checked: boolean;
  label: string;
  count?: number | string | null;
}>();
const emit = defineEmits<{ change: [value: string]; done: [] }>();
let pointerHandled = false;
function click(event: MouseEvent) {
  if (event.detail <= 0) return;
  // 弹层可能随点击卸载，先提交。键盘产生的 click 仍交给原生 change。
  pointerHandled = true;
  emit('change', props.value);
  emit('done');
  queueMicrotask(() => {
    pointerHandled = false;
  });
}
function change() {
  if (!pointerHandled) emit('change', props.value);
  pointerHandled = false;
}
</script>
<template>
  <label class="list-filter-option" :data-filter-value="value">
    <input type="radio" :name="name" :value="value" :checked="checked" @click="click" @change="change" />
    <span class="tc-filter-option-label">{{ label }}</span>
    <small v-if="count != null" class="tc-filter-option-count">{{ count }}</small>
  </label>
</template>
