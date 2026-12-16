<script setup lang="ts">
import type { ConfigDraftOwner } from './contracts';
import type { ConfigActions } from './configActions';
import ConfigRoxyTool from './tools/ConfigRoxyTool.vue';
import ConfigConnectionTool from './tools/ConfigConnectionTool.vue';
import ConfigSentinelTool from './tools/ConfigSentinelTool.vue';
import ConfigIntegrationCheckTool from './tools/ConfigIntegrationCheckTool.vue';
import ConfigConcurrencyTool from './tools/ConfigConcurrencyTool.vue';
import { useConfigToolPresentation } from './tools/useConfigToolPresentation';

const props = withDefaults(
  defineProps<{
    owner: ConfigDraftOwner;
    actions: ConfigActions;
    tool: 'roxy' | 'proxy' | 'butler' | 'sentinel' | 'sub2api' | 'c2a' | 'concurrency';
    active?: boolean;
  }>(),
  { active: true },
);

const { state, busy, roxy, sentinel, concurrency, selectWorkspaceValues, saveWorkspace } =
  useConfigToolPresentation(props);
</script>

<template>
  <div class="config-tool-panel-v2 config-action-tools" :data-config-tool="tool" :aria-busy="busy">
    <ConfigRoxyTool
      v-if="tool === 'roxy'"
      :busy="busy"
      :state="state"
      :presentation="roxy"
      @select="selectWorkspaceValues"
      @load="actions.loadRoxyWorkspaces()"
      @save="saveWorkspace"
    />
    <ConfigConnectionTool
      v-else-if="tool === 'proxy' || tool === 'butler'"
      :tool="tool"
      :busy="busy"
      @test-proxy="actions.testProxy()"
      @test-butler="actions.testButler()"
    />
    <ConfigSentinelTool
      v-else-if="tool === 'sentinel'"
      :busy="busy"
      :state="state"
      :presentation="sentinel"
      @check="actions.checkSentinel()"
      @refresh="actions.refreshSentinel()"
    />
    <ConfigIntegrationCheckTool
      v-else-if="tool === 'sub2api' || tool === 'c2a'"
      :tool="tool"
      :busy="busy"
      @refresh-sub2-api="actions.refreshSub2Api()"
      @check-sub2-api="actions.checkSub2Api()"
      @refresh-c2a="actions.refreshC2a()"
      @check-c2a="actions.checkC2a()"
    />
    <ConfigConcurrencyTool
      v-else-if="tool === 'concurrency'"
      :busy="busy"
      :state="state"
      :presentation="concurrency"
      @refresh="actions.refreshConcurrency()"
      @refresh-details="actions.refreshConcurrency({ details: true })"
      @load-preview="actions.loadConcurrencyPreview()"
      @apply-preview="actions.applyConcurrencyPreview()"
      @locate-tasks="actions.locateConcurrencyTasks($event)"
    />
  </div>
</template>

<style scoped src="./tools/action-tools.css"></style>
