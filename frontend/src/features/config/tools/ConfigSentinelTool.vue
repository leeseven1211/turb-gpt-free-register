<script setup lang="ts">
import type { ConfigActionState } from '../configActions';
import { display } from './configToolPresentation';
import type { useConfigToolPresentation } from './useConfigToolPresentation';

const props = defineProps<{
  busy: boolean;
  state: ConfigActionState;
  presentation: ReturnType<typeof useConfigToolPresentation>['sentinel'];
}>();

const emit = defineEmits<{
  check: [];
  refresh: [];
}>();

const { candidate, builtin, comparison, staticStatus, checkedAt } = props.presentation;
</script>

<template>
  <div class="config-tool-head">
    <strong>Sentinel 检查</strong>
    <p class="hint">手动获取候选资源；不自动切换现用版本。</p>
  </div>
  <div class="config-tool-controls">
    <button
      type="button"
      class="btn"
      data-config-action="check-sentinel"
      :disabled="busy || !!state.snapshot?.running"
      @click="emit('check')"
    >
      {{ state.posting || state.snapshot?.running ? '检查中…' : '检查 Sentinel 更新' }}
    </button>
    <button type="button" class="btn" :disabled="busy" @click="emit('refresh')">刷新状态</button>
  </div>
  <dl class="config-tool-facts">
    <div>
      <dt>当前内置版本</dt>
      <dd>{{ display(builtin.version, '读取后显示') }}</dd>
    </div>
    <div>
      <dt>发现版本</dt>
      <dd>{{ display(candidate.version, '尚未发现') }}</dd>
    </div>
    <div>
      <dt>上次检查时间</dt>
      <dd>{{ checkedAt }}</dd>
    </div>
    <div>
      <dt>版本比较</dt>
      <dd>{{ comparison }}</dd>
    </div>
    <div>
      <dt>generic 静态检查</dt>
      <dd>{{ staticStatus(candidate.generic_status) }}</dd>
    </div>
    <div>
      <dt>Proto2 静态检查</dt>
      <dd>{{ staticStatus(candidate.proto2_status) }}</dd>
    </div>
  </dl>
</template>

<style scoped src="./action-tools.css"></style>
