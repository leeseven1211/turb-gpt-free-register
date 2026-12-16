<script setup lang="ts">
defineProps<{
  targetTeam: { team_id: string; effective_name: string } | null;
  visible?: boolean;
  selectedCount: number;
  total: number;
  submitting: boolean;
}>();

const emit = defineEmits<{
  submitSelected: [];
  submitFiltered: [];
  exit: [];
}>();
</script>
<template>
  <div v-if="targetTeam && visible" class="ac-team-target-banner" role="region" aria-label="Team 候选选人">
    <div class="ac-team-target-banner__info">
      <span
        >正在为工作区【<strong>{{ targetTeam.effective_name || `#${targetTeam.team_id}` }}</strong
        >】挑选候选账号 · 当前已勾选 <strong>{{ selectedCount }}</strong> 个</span
      >
    </div>
    <div class="ac-team-target-banner__actions">
      <button
        type="button"
        class="ac-button"
        :disabled="selectedCount < 1 || submitting"
        @click="emit('submitSelected')"
      >
        已选账号下一步 ({{ selectedCount }})
      </button>
      <button
        type="button"
        class="ac-button"
        :disabled="total < 1 || submitting"
        @click="emit('submitFiltered')"
      >
        {{ submitting ? '正在固定名单…' : `按当前筛选结果全量加入 (${total})` }}
      </button>
      <button type="button" class="ac-link" @click="emit('exit')">退出选人并返回 Team</button>
    </div>
  </div>
</template>
