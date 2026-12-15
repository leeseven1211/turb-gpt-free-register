<script setup lang="ts">
defineProps<{
  tool: 'sub2api' | 'c2a';
  busy: boolean;
}>();

const emit = defineEmits<{
  refreshSub2Api: [];
  checkSub2Api: [];
  refreshC2a: [];
  checkC2a: [];
}>();
</script>

<template>
  <template v-if="tool === 'sub2api'">
    <div class="config-tool-head">
      <strong>Sub2API 同步与巡检</strong>
      <p class="hint">
        使用已保存配置检查远端异常账号；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → Sub2API
        同步与异常巡检」维护，巡检范围在本页「巡检范围」维护。修复进度可在任务中心查看。
      </p>
    </div>
    <div class="config-tool-controls">
      <button type="button" class="btn" :disabled="busy" @click="emit('refreshSub2Api')">查看状态</button>
      <button
        type="button"
        class="btn"
        data-config-action="check-sub2api"
        :disabled="busy"
        @click="emit('checkSub2Api')"
      >
        立即巡检
      </button>
    </div>
  </template>
  <template v-else>
    <div class="config-tool-head">
      <strong>C2A 同步与巡检</strong>
      <p class="hint">
        立即巡检使用已保存的 C2A 配置；巡检开关、间隔和冷却在「系统与维护 → 定时任务 → C2A
        异常巡检」维护。扫描和修复任务可在任务中心查看。
      </p>
    </div>
    <div class="config-tool-controls">
      <button type="button" class="btn" :disabled="busy" @click="emit('refreshC2a')">查看状态</button>
      <button
        type="button"
        class="btn"
        data-config-action="check-c2a"
        :disabled="busy"
        @click="emit('checkC2a')"
      >
        立即巡检
      </button>
    </div>
  </template>
</template>

<style scoped src="./action-tools.css"></style>
