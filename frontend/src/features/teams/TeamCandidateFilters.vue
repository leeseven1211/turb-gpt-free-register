<script setup lang="ts">
import { computed } from 'vue';

const props = defineProps<{
  searchDraft: string;
  scopeUnassignedOnly: boolean;
  filterHasToken: boolean;
  filterHasPassword: boolean;
  filterTotpEnabled: boolean;
  filterIncludeArchived: boolean;
  showPastePanel: boolean;
}>();

const emit = defineEmits<{
  'update:scopeUnassignedOnly': [value: boolean];
  'update:filterHasToken': [value: boolean];
  'update:filterHasPassword': [value: boolean];
  'update:filterTotpEnabled': [value: boolean];
  'update:filterIncludeArchived': [value: boolean];
  'update:showPastePanel': [value: boolean];
  'search-input': [event: Event];
  'submit-search': [event: KeyboardEvent];
  'composition-start': [];
  'composition-end': [event: CompositionEvent];
  'apply-filters': [];
  clear: [];
}>();

const scopeUnassignedOnly = computed({
  get: () => props.scopeUnassignedOnly,
  set: (value: boolean) => emit('update:scopeUnassignedOnly', value),
});

const filterHasToken = computed({
  get: () => props.filterHasToken,
  set: (value: boolean) => emit('update:filterHasToken', value),
});

const filterHasPassword = computed({
  get: () => props.filterHasPassword,
  set: (value: boolean) => emit('update:filterHasPassword', value),
});

const filterTotpEnabled = computed({
  get: () => props.filterTotpEnabled,
  set: (value: boolean) => emit('update:filterTotpEnabled', value),
});

const filterIncludeArchived = computed({
  get: () => props.filterIncludeArchived,
  set: (value: boolean) => emit('update:filterIncludeArchived', value),
});

const showPastePanel = computed({
  get: () => props.showPastePanel,
  set: (value: boolean) => emit('update:showPastePanel', value),
});
</script>

<template>
  <!-- 搜索与快捷过滤胶囊 -->
  <div style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;">
    <div class="tm-search-box" style="flex: 1 1 260px; max-width: 340px;">
      <svg class="tm-search-box__icon" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      <input
        :value="searchDraft"
        type="search"
        placeholder="搜索候选账号邮箱或 #ID…"
        aria-label="搜索候选账号"
        @input="emit('search-input', $event)"
        @keydown.enter="emit('submit-search', $event)"
        @compositionstart="emit('composition-start')"
        @compositionend="emit('composition-end', $event)"
      />
      <button
        v-if="searchDraft"
        type="button"
        class="tm-search-box__clear"
        aria-label="清空搜索"
        @click="emit('clear')"
      >
        ×
      </button>
    </div>

    <button
      type="button"
      class="tm-btn tm-btn--sm"
      @click="showPastePanel = !showPastePanel"
    >
      {{ showPastePanel ? '收起批量粘贴解析' : '批量粘贴邮箱或账号 ID' }}
    </button>
  </div>

  <div class="tm-filter-pills" role="group" aria-label="候选筛选条件">
    <button
      type="button"
      class="tm-pill-toggle"
      :class="{ 'is-active': scopeUnassignedOnly }"
      @click="
        scopeUnassignedOnly = !scopeUnassignedOnly;
        emit('apply-filters');
      "
    >
      仅未归属任何 Team
    </button>
    <button
      type="button"
      class="tm-pill-toggle"
      :class="{ 'is-active': filterHasToken }"
      @click="
        filterHasToken = !filterHasToken;
        emit('apply-filters');
      "
    >
      有 Token
    </button>
    <button
      type="button"
      class="tm-pill-toggle"
      :class="{ 'is-active': filterHasPassword }"
      @click="
        filterHasPassword = !filterHasPassword;
        emit('apply-filters');
      "
    >
      有密码
    </button>
    <button
      type="button"
      class="tm-pill-toggle"
      :class="{ 'is-active': filterTotpEnabled }"
      @click="
        filterTotpEnabled = !filterTotpEnabled;
        emit('apply-filters');
      "
    >
      已启用 2FA
    </button>
    <button
      type="button"
      class="tm-pill-toggle"
      :class="{ 'is-active': filterIncludeArchived }"
      @click="
        filterIncludeArchived = !filterIncludeArchived;
        emit('apply-filters');
      "
    >
      包含归档账号
    </button>
  </div>
</template>
