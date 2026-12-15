<script setup lang="ts">
import ChoiceSurface from '../../components/ChoiceSurface.vue';
import { computed, ref, watch } from 'vue';
import type { ConfigOption } from './contracts';

defineOptions({ inheritAttrs: false });

const props = withDefaults(
  defineProps<{
    label: string;
    values: string[];
    options: ConfigOption[];
    country?: boolean;
    emptyLabel?: string;
    emptySearchText?: string;
    emptyOptionsText?: string;
    placeholder?: string;
    single?: boolean;
    disabled?: boolean;
  }>(),
  {
    emptyLabel: '未选择',
    emptySearchText: '未找到匹配选项',
    emptyOptionsText: '暂无可选项',
  },
);
const emit = defineEmits<{ change: [values: string[]] }>();
const query = ref('');
const open = ref(false);
const searchInput = ref<HTMLInputElement>();
const trigger = ref<HTMLButtonElement>();
let leavingByTab = false;

const all = computed<ConfigOption[]>(() => [
  ...props.values
    .filter((value) => value !== '' && !props.options.some((item) => item.value === value))
    .map((value) => ({ value, label: `当前值（${value}）` })),
  ...props.options,
]);

const searchable = computed(() => {
  let englishNames: Intl.DisplayNames | undefined;
  if (props.country) {
    try {
      englishNames = new Intl.DisplayNames(['en'], { type: 'region' });
    } catch {
      /* 不支持时仍可搜索中文和代码。 */
    }
  }
  return all.value.map((item) => {
    let english = '';
    if (englishNames && /^[A-Za-z]{2}$/.test(item.value)) {
      try {
        english = englishNames.of(item.value.toUpperCase()) || '';
      } catch {
        /* 历史未知值保留原标签。 */
      }
    }
    const normalizedValue = item.value.replace(/::/g, ' ');
    return {
      item,
      text: `${item.value} ${normalizedValue} ${item.label} ${english} ${item.reason || ''}`.toLowerCase(),
    };
  });
});

const filtered = computed(() => {
  const search = query.value.trim().toLowerCase();
  if (!search) return all.value;
  if (props.country && /^[a-z]{2}$/.test(search)) {
    const exactCode = all.value.find((item) => item.value.toLowerCase() === search);
    if (exactCode) {
      if (props.single) return [exactCode];
      return [
        exactCode,
        ...searchable.value
          .filter(({ item, text }) => item.value !== exactCode.value && text.includes(search))
          .map(({ item }) => item),
      ];
    }
  }
  const tokens = search.split(/\s+/);
  const matches = searchable.value
    .filter(({ text }) => tokens.every((token) => text.includes(token)))
    .map(({ item }) => item);
  const exactMatches = matches.filter(
    (item) => item.value.toLowerCase() === search || item.label.toLowerCase() === search,
  );
  if (!exactMatches.length || exactMatches.length === matches.length) return matches;
  const exactSet = new Set(exactMatches);
  return [...exactMatches, ...matches.filter((item) => !exactSet.has(item))];
});

const summary = computed(
  () =>
    props.values.map((value) => all.value.find((item) => item.value === value)?.label || value).join('、') ||
    props.emptyLabel,
);

const searchPlaceholder = computed(
  () => props.placeholder || (props.country ? '搜索国家名称或代码' : '搜索并筛选'),
);

function toggle(value: string) {
  if (props.disabled) return;
  if (props.single) {
    emit('change', [value]);
    open.value = false;
    return;
  }
  if (value === '') {
    emit('change', []);
    return;
  }
  emit(
    'change',
    props.values.includes(value) ? props.values.filter((item) => item !== value) : [...props.values, value],
  );
}

function isSelected(value: string) {
  return props.values.includes(value) || (value === '' && props.values.length === 0);
}

function setOpen(value: boolean) {
  if (value) query.value = '';
  open.value = value;
}

function focusSearch(event: Event) {
  event.preventDefault();
  searchInput.value?.focus({ preventScroll: true });
}

function leaveOnTab(event: KeyboardEvent) {
  if (event.key !== 'Tab' || event.isComposing || event.altKey || event.ctrlKey || event.metaKey) return;
  const menu = event.currentTarget as HTMLElement;
  if (menu.closest('dialog')) return;
  const controls = menu.querySelectorAll<HTMLElement>('input:not(:disabled), button:not(:disabled)');
  const edge = event.shiftKey ? controls[0] : controls[controls.length - 1];
  if (event.target !== edge || !trigger.value) return;

  // 从触发器继续表单的原有 Tab 顺序，避免浮层在边缘将焦点绕回列表。
  event.stopPropagation();
  if (event.shiftKey) event.preventDefault();
  leavingByTab = true;
  trigger.value.focus({ preventScroll: true });
  open.value = false;
}

function onCloseAutoFocus(event: Event) {
  if (leavingByTab) event.preventDefault();
  leavingByTab = false;
}

watch(
  () => props.disabled,
  (disabled) => {
    if (disabled) open.value = false;
  },
);

function keyboard(event: KeyboardEvent) {
  if (event.isComposing) return;
  const menu = event.currentTarget as HTMLElement;
  if (event.target === searchInput.value) {
    if (event.key === 'Enter') {
      event.preventDefault();
      const first = filtered.value.find((item) => !item.disabled);
      if (first) toggle(first.value);
    } else if (['ArrowDown', 'ArrowUp'].includes(event.key)) {
      event.preventDefault();
      const buttons = menu.querySelectorAll<HTMLButtonElement>('[data-choice]:not(:disabled)');
      buttons[event.key === 'ArrowDown' ? 0 : buttons.length - 1]?.focus();
    }
    return;
  }
  if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
  const buttons = Array.from(menu.querySelectorAll<HTMLButtonElement>('[data-choice]:not(:disabled)'));
  const index = buttons.indexOf(event.target as HTMLButtonElement);
  if (index < 0 || !buttons.length) return;
  event.preventDefault();
  const target =
    event.key === 'Home'
      ? 0
      : event.key === 'End'
        ? buttons.length - 1
        : (index + (['ArrowUp', 'ArrowLeft'].includes(event.key) ? -1 : 1) + buttons.length) % buttons.length;
  buttons[target]?.focus();
}
</script>

<template>
  <ChoiceSurface
    :open="open"
    :label="label"
    sheet
    keep-input
    @update:open="setOpen"
    @open-auto-focus="focusSearch"
    @close-auto-focus="onCloseAutoFocus"
  >
    <template #trigger>
      <button
        ref="trigger"
        v-bind="$attrs"
        type="button"
        class="config-vue-picker"
        :aria-label="`${label}：${summary}`"
        :disabled="disabled"
        :title="summary"
      >
        {{ summary }}
      </button>
    </template>
    <div
      v-bind="typeof $attrs.id === 'string' ? { 'aria-labelledby': $attrs.id } : {}"
      class="config-vue-picker-menu"
      @keydown.capture="leaveOnTab"
      @keydown="keyboard"
    >
      <input
        ref="searchInput"
        v-model="query"
        type="search"
        :disabled="disabled"
        :aria-label="`搜索${label}`"
        :placeholder="searchPlaceholder"
      />
      <div
        v-if="open && !single && values.length"
        class="config-vue-chips"
        :aria-label="country ? '已选国家，可点击移除' : `已选${label}，可点击移除`"
      >
        <button
          v-for="value in values"
          :key="value"
          type="button"
          class="config-vue-chip"
          :aria-label="`移除 ${value}`"
          @click="toggle(value)"
        >
          {{ all.find((item) => item.value === value)?.label || value }} ×
        </button>
      </div>
      <div v-if="open" class="config-vue-picker-options" :aria-label="label" role="group">
        <button
          v-for="option in filtered"
          :key="option.value"
          type="button"
          data-choice
          :disabled="option.disabled"
          :aria-pressed="isSelected(option.value)"
          :title="option.reason"
          @click="toggle(option.value)"
        >
          <span class="config-vue-choice-mark" aria-hidden="true">{{
            isSelected(option.value) ? '✓' : '○'
          }}</span>
          <span class="config-vue-choice-label">
            {{ option.label }}{{ option.disabled && option.reason ? `（${option.reason}）` : '' }}
          </span>
        </button>
      </div>
      <p v-if="open && !filtered.length" class="hint config-vue-picker-empty" role="status">
        {{ all.length ? emptySearchText : emptyOptionsText }}
      </p>
    </div>
  </ChoiceSurface>
</template>

<style>
.choice-sheet[open] .config-vue-picker-menu {
  width: 100%;
  max-height: none;
  min-height: 0;
  padding: 12px;
  overflow: auto;
}
.choice-sheet[open] .config-vue-picker-options {
  flex: 1 1 auto;
  min-height: 48px;
  max-height: 42dvh;
  overscroll-behavior: contain;
}
.choice-sheet[open] .config-vue-picker-menu input[type='search'] {
  flex: none;
  min-height: 44px;
  font-size: 16px;
}
</style>
