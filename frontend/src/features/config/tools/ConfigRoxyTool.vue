<script setup lang="ts">
import type { ConfigActionState } from '../configActions';
import ConfigChoicePicker from '../ConfigChoicePicker.vue';
import type { useConfigToolPresentation } from './useConfigToolPresentation';

const props = defineProps<{
  busy: boolean;
  state: ConfigActionState;
  presentation: ReturnType<typeof useConfigToolPresentation>['roxy'];
}>();

const emit = defineEmits<{
  select: [values: string[]];
  load: [];
  save: [];
}>();

const { workspaceSelection, roxyWorkspaceOptions, roxyEmptyLabel, selectedWorkspace, unavailable } =
  props.presentation;
</script>

<template>
  <div class="config-tool-head">
    <strong>团队 / 项目选择</strong>
    <p class="hint">获取已保存连接中的团队与项目，选择后单独保存。</p>
  </div>
  <div class="config-tool-picker-group">
    <span class="config-tool-field-label">团队 / 项目</span>
    <div class="config-tool-controls config-tool-controls--roxy">
      <ConfigChoicePicker
        class="config-roxy-picker"
        data-roxy-workspace-picker
        label="团队 / 项目"
        single
        :disabled="busy || !!unavailable"
        :values="selectedWorkspace ? [workspaceSelection] : []"
        :options="roxyWorkspaceOptions"
        :empty-label="roxyEmptyLabel"
        empty-options-text="请先点击「获取团队」加载列表"
        placeholder="搜索团队、项目名称或 ID"
        @change="emit('select', $event)"
      />
      <button
        type="button"
        class="btn"
        data-config-action="load-roxy"
        :disabled="busy || !!unavailable"
        @click="emit('load')"
      >
        {{ state.loading ? '正在获取…' : '获取团队' }}
      </button>
      <button
        type="button"
        class="btn primary"
        data-config-action="save-roxy"
        :disabled="busy || !selectedWorkspace || !!unavailable"
        @click="emit('save')"
      >
        {{ state.posting ? '正在保存…' : '保存选择' }}
      </button>
    </div>
  </div>
  <p v-if="unavailable" class="config-tool-notice" role="status">{{ unavailable }}</p>
</template>

<style scoped src="./action-tools.css"></style>
