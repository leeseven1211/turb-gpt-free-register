<script setup lang="ts">
import { computed } from 'vue';
import type { ConfigActions, ConfigActionName } from './configActions';

const props = defineProps<{ actions: ConfigActions; fieldKey: string }>();
const mapping: Record<
  string,
  {
    name: ConfigActionName;
    label: string;
    accessibleLabel: string;
    loadingLabel?: string;
    feedback?: boolean;
    run: () => Promise<void>;
  }
> = {
  SALES_LIANDONG_TOKEN: {
    name: 'liandongBrowserToken',
    label: '从浏览器获取',
    accessibleLabel: '从 Chrome 获取链动小铺 Token',
    loadingLabel: '获取中…',
    feedback: true,
    run: () => props.actions.getLiandongBrowserToken(),
  },
};
const action = computed(() => mapping[props.fieldKey]);
const state = computed(() => (action.value ? props.actions.states[action.value.name] : null));
</script>

<template>
  <div v-if="action && state" class="config-field-actions" :aria-busy="state.loading || state.posting">
    <button
      type="button"
      class="btn"
      :aria-label="action.accessibleLabel"
      :aria-describedby="
        action.feedback && state.text ? `config-field-action-${fieldKey}-feedback` : undefined
      "
      :disabled="state.loading || state.posting"
      :data-config-field-action="fieldKey"
      @click="action.run()"
    >
      {{ state.loading || state.posting ? action.loadingLabel || '正在查询…' : action.label }}
    </button>
    <p
      v-if="action.feedback && state.text"
      :id="`config-field-action-${fieldKey}-feedback`"
      class="config-field-action-feedback"
      :class="state.error ? 'config-vue-error' : 'hint'"
      :role="state.error ? 'alert' : 'status'"
    >
      {{ state.text }}
    </p>
  </div>
</template>

<style scoped>
.config-field-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}

button {
  min-height: 32px;
}

.config-field-action-feedback {
  flex-basis: 100%;
  margin: 0;
}
</style>
