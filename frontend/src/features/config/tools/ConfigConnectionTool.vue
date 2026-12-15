<script setup lang="ts">
defineProps<{
  tool: 'proxy' | 'butler';
  busy: boolean;
}>();

const emit = defineEmits<{
  testProxy: [];
  testButler: [];
}>();
</script>

<template>
  <template v-if="tool === 'proxy'">
    <div class="config-tool-head">
      <strong>代理供应商本地联调</strong>
      <p class="hint">会实际提取并检测 1 个 IP，可能产生少量流量或配额消耗。API 请求会绕过系统代理。</p>
    </div>
    <div class="config-tool-controls">
      <button
        type="button"
        class="btn"
        data-config-action="test-proxy"
        :disabled="busy"
        @click="emit('testProxy')"
      >
        {{ busy ? '正在测试…' : '提取并测试 1 个 IP' }}
      </button>
    </div>
  </template>
  <template v-else>
    <div class="config-tool-head config-tool-head--inline">
      <strong>Email Butler 连接与权限</strong>
      <button
        type="button"
        class="btn"
        data-config-action="test-butler"
        :disabled="busy"
        @click="emit('testButler')"
      >
        {{ busy ? '正在检测…' : '测试连接与权限' }}
      </button>
    </div>
  </template>
</template>

<style scoped src="./action-tools.css"></style>
