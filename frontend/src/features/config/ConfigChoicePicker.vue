<script setup lang="ts">
import {computed, nextTick, onBeforeUnmount, onMounted, ref} from 'vue';
import type {ConfigOption} from './contracts';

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
const emit = defineEmits<{change: [values: string[]]}>();
const query = ref('');
const root = ref<HTMLDetailsElement>();

const all = computed<ConfigOption[]>(() => [
  ...props.values
    .filter(value => value !== '' && !props.options.some(item => item.value === value))
    .map(value => ({value, label: `当前值（${value}）`})),
  ...props.options,
]);

const searchable = computed(() => {
  let englishNames: Intl.DisplayNames | undefined;
  if (props.country) {
    try {englishNames = new Intl.DisplayNames(['en'], {type: 'region'});} catch { /* 不支持时仍可搜索中文和代码。 */ }
  }
  return all.value.map(item => {
    let english = '';
    if (englishNames && /^[A-Za-z]{2}$/.test(item.value)) {
      try {english = englishNames.of(item.value.toUpperCase()) || '';} catch { /* 历史未知值保留原标签。 */ }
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
    const exactCode = all.value.find(item => item.value.toLowerCase() === search);
    if (exactCode) {
      if (props.single) return [exactCode];
      return [
        exactCode,
        ...searchable.value
          .filter(({item, text}) => item.value !== exactCode.value && text.includes(search))
          .map(({item}) => item),
      ];
    }
  }
  const tokens = search.split(/\s+/);
  const matches = searchable.value
    .filter(({text}) => tokens.every(token => text.includes(token)))
    .map(({item}) => item);
  const exactMatches = matches.filter(
    item => item.value.toLowerCase() === search || item.label.toLowerCase() === search,
  );
  if (!exactMatches.length || exactMatches.length === matches.length) return matches;
  const exactSet = new Set(exactMatches);
  return [...exactMatches, ...matches.filter(item => !exactSet.has(item))];
});

const summary = computed(
  () => props.values.map(value => all.value.find(item => item.value === value)?.label || value).join('、') || props.emptyLabel,
);

const searchPlaceholder = computed(
  () => props.placeholder || (props.country ? '搜索国家名称或代码' : '搜索并筛选'),
);

function toggle(value: string) {
  if (props.disabled) return;
  if (props.single) {
    emit('change', [value]);
    close(true);
    return;
  }
  emit('change', props.values.includes(value) ? props.values.filter(item => item !== value) : [...props.values, value]);
}

function close(restoreFocus = false) {
  if (!root.value) return;
  root.value.open = false;
  if (restoreFocus) root.value.querySelector('summary')?.focus();
}

async function opened() {
  if (!root.value?.open) return;
  if (props.disabled) {close(); return;}
  query.value = '';
  await nextTick();
  if (root.value?.open) root.value.querySelector<HTMLInputElement>('input[type=search]')?.focus();
}

function outside(event: Event) {
  if (root.value?.open && !root.value.contains(event.target as Node)) close();
}
onMounted(() => {
  document.addEventListener('pointerdown', outside);
  document.addEventListener('focusin', outside);
});
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', outside);
  document.removeEventListener('focusin', outside);
});

function keyboard(event: KeyboardEvent) {
  if (props.disabled) {event.preventDefault(); return;}
  if (event.isComposing) return;
  if (event.key === 'Escape') {
    event.preventDefault();
    close(true);
    return;
  }
  if ((event.target as HTMLElement).matches('input[type=search]')) {
    if (event.key === 'Enter') {
      event.preventDefault();
      const first = filtered.value.find(item => !item.disabled);
      if (first) toggle(first.value);
    } else if (['ArrowDown', 'ArrowUp'].includes(event.key)) {
      event.preventDefault();
      const buttons = root.value?.querySelectorAll<HTMLButtonElement>('[data-choice]:not(:disabled)');
      buttons?.[event.key === 'ArrowDown' ? 0 : buttons.length - 1]?.focus();
    }
    return;
  }
  if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
  const buttons = Array.from(root.value?.querySelectorAll<HTMLButtonElement>('[data-choice]:not(:disabled)') || []);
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
  <details
    ref="root"
    class="config-vue-picker"
    :class="{'is-disabled': disabled}"
    :tabindex="single ? -1 : undefined"
    @keydown="keyboard"
    @toggle="opened"
  >
    <summary
      :aria-label="`${label}：${summary}`"
      :aria-disabled="disabled || undefined"
      :tabindex="disabled ? -1 : undefined"
      :title="summary"
      @click="disabled && $event.preventDefault()"
    >{{ summary }}</summary>
    <div class="config-vue-picker-menu">
      <input
        v-model="query"
        type="search"
        :disabled="disabled"
        :aria-label="`搜索${label}`"
        :placeholder="searchPlaceholder"
      />
      <div
        v-if="!single && values.length"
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
          {{ all.find(item => item.value === value)?.label || value }} ×
        </button>
      </div>
      <div class="config-vue-picker-options" :aria-label="label" role="group">
        <button
          v-for="option in filtered"
          :key="option.value"
          type="button"
          data-choice
          :disabled="option.disabled"
          :aria-pressed="values.includes(option.value)"
          :title="option.reason"
          @click="toggle(option.value)"
        >
          <span class="config-vue-choice-mark" aria-hidden="true">{{ values.includes(option.value) ? '✓' : '○' }}</span>
          <span class="config-vue-choice-label">
            {{ option.label }}{{ option.disabled && option.reason ? `（${option.reason}）` : '' }}
          </span>
        </button>
      </div>
      <p v-if="!filtered.length" class="hint config-vue-picker-empty" role="status">
        {{ all.length ? emptySearchText : emptyOptionsText }}
      </p>
    </div>
  </details>
</template>
