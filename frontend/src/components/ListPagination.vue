<script setup lang="ts">
import { usePageScroll } from '../shared/usePageScroll';
import { computed, ref, watch } from 'vue';

const props = withDefaults(
  defineProps<{
    page: number;
    size: number;
    total: number;
    pages?: number;
    busy?: boolean;
    compact?: boolean;
    label?: string;
    pageSizes?: number[];
  }>(),
  { busy: false, label: '列表分页', pageSizes: () => [20, 50, 100] },
);
const emit = defineEmits<{ 'update:page': [number]; 'update:size': [number] }>();
const { pager } = usePageScroll(() => `${props.page}:${props.size}`);
const count = computed(() => Math.max(0, Math.floor(props.total) || 0));
const pageSize = computed(() => Math.max(1, Math.floor(props.size) || 1));
const pageCount = computed(() =>
  Math.max(1, Math.floor(props.pages || Math.ceil(count.value / pageSize.value)) || 1),
);
const current = computed(() => Math.min(pageCount.value, Math.max(1, Math.floor(props.page) || 1)));
const rangeStart = computed(() =>
  count.value ? Math.min(count.value, (current.value - 1) * pageSize.value + 1) : 0,
);
const rangeEnd = computed(() => Math.min(count.value, current.value * pageSize.value));
const sizes = computed(() =>
  [...new Set([...props.pageSizes, pageSize.value])]
    .filter((value) => Number.isInteger(value) && value > 0)
    .sort((a, b) => a - b),
);
const draft = ref(String(current.value));
const jumpError = ref(false);
watch([current, pageCount], () => {
  draft.value = String(current.value);
  jumpError.value = false;
});

// 首尾始终可见，中间只保留当前页邻近项；大列表不生成全部页码。
const pageItems = computed(() => {
  const total = pageCount.value;
  if (total <= 7) return Array.from({ length: total }, (_, index) => index + 1);
  if (current.value <= 4) return [1, 2, 3, 4, 5, 'after', total] as const;
  if (current.value >= total - 3)
    return [1, 'before', total - 4, total - 3, total - 2, total - 1, total] as const;
  return [1, 'before', current.value - 1, current.value, current.value + 1, 'after', total] as const;
});
function goTo(value: number) {
  if (props.busy || !count.value) return;
  const next = Math.min(pageCount.value, Math.max(1, value));
  draft.value = String(next);
  jumpError.value = false;
  if (next !== current.value) emit('update:page', next);
}
function jump() {
  if (props.busy || !count.value) return;
  const value = Number(draft.value.trim());
  if (!/^\d+$/.test(draft.value.trim()) || !Number.isSafeInteger(value)) {
    jumpError.value = true;
    return;
  }
  goTo(value);
}
function changeSize(event: Event) {
  if (props.busy) return;
  const next = Number((event.target as HTMLSelectElement).value);
  if (!sizes.value.includes(next) || next === pageSize.value) return;
  emit('update:page', 1);
  emit('update:size', next);
}
</script>
<template>
  <nav
    ref="pager"
    class="tc-pagination list-pagination"
    :class="{ 'list-pagination--compact': compact }"
    :aria-label="label"
    :aria-busy="busy"
  >
    <div class="list-pagination__layout">
      <div class="list-pagination__controls">
        <div class="list-pagination__pages">
          <button
            type="button"
            class="list-pagination__button list-pagination__previous"
            :disabled="busy || !count || current <= 1"
            @click="goTo(current - 1)"
          >
            上一页
          </button>
          <template v-for="item in pageItems" :key="item">
            <button
              v-if="typeof item === 'number'"
              type="button"
              class="list-pagination__button list-pagination__number"
              :class="{ 'is-current': item === current }"
              :aria-label="`第 ${item} 页`"
              :aria-current="item === current ? 'page' : undefined"
              :disabled="busy || !count || item === current"
              @click="goTo(item)"
            >
              {{ item }}
            </button>
            <span v-else class="list-pagination__ellipsis" aria-hidden="true">…</span>
          </template>
          <span class="list-pagination__mobile-page" aria-live="polite">{{ current }} / {{ pageCount }}</span>
          <button
            type="button"
            class="list-pagination__button list-pagination__next"
            :disabled="busy || !count || current >= pageCount"
            @click="goTo(current + 1)"
          >
            下一页
          </button>
        </div>
        <form class="list-pagination__jump" novalidate @submit.prevent="jump">
          <label
            >跳至
            <input
              v-model="draft"
              aria-label="跳转页码"
              :aria-invalid="jumpError || undefined"
              :title="`输入 1 至 ${pageCount} 的整数页码`"
              type="text"
              inputmode="numeric"
              pattern="[0-9]*"
              autocomplete="off"
              :disabled="busy || !count || pageCount <= 1"
              @input="jumpError = false"
            />
            页</label
          >
          <button class="list-pagination__button" type="submit" :disabled="busy || !count || pageCount <= 1">
            跳转
          </button>
        </form>
      </div>
      <div class="list-pagination__meta">
        <span class="list-pagination__range" aria-live="polite"
          ><span v-if="count">{{ rangeStart.toLocaleString() }}–{{ rangeEnd.toLocaleString() }} / </span>共
          {{ count.toLocaleString() }} 条</span
        >
        <label class="list-pagination__size"
          >每页
          <select aria-label="每页条数" :value="pageSize" :disabled="busy" @change="changeSize">
            <option v-for="value in sizes" :key="value" :value="value">{{ value }} 条</option>
          </select></label
        >
      </div>
      <span v-if="jumpError" class="list-pagination__error" role="alert">请输入整数页码</span>
    </div>
  </nav>
</template>
<style scoped src="./listPagination.css"></style>
