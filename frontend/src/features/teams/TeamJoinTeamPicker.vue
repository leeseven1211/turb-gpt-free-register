<script setup lang="ts">
import type { TeamDTO } from './contracts';

defineProps<{
  needsTeamPicker: boolean;
  selectedTeamId: string;
  teamsLoading: boolean;
  submitting: boolean;
  savingLimit: boolean;
  availableTeams: TeamDTO[];
  teamsError: string;
  formatNullableCount: (
    value: number | null | undefined,
    nullText?: string,
    suffix?: string,
  ) => string;
}>();

const emit = defineEmits<{
  teamDropdownChange: [event: Event];
  retry: [];
}>();
</script>

<template>
  <div v-if="needsTeamPicker" class="tm-field">
    <span class="tm-field__label">目标 Team 工作区</span>
    <select
      :value="selectedTeamId"
      :disabled="teamsLoading || submitting || savingLimit"
      aria-label="选择目标 Team"
      @change="emit('teamDropdownChange', $event)"
    >
      <option value="">
        {{ teamsLoading ? '正在加载可用 Team…' : '请选择一个已绑定的 Team' }}
      </option>
      <option
        v-for="t in availableTeams"
        :key="t.id"
        :value="t.id"
      >
        {{ t.display_name || t.name || t.workspace_id }}（{{ t.workspace_id }} · 成员 {{ formatNullableCount(t.confirmed_member_count, '待同步') }}）
      </option>
    </select>
    <div v-if="teamsError" class="tm-banner tm-banner--danger" role="alert">
      <div class="tm-banner__copy">{{ teamsError }}</div>
      <button
        type="button"
        class="tm-btn tm-btn--sm"
        @click="emit('retry')"
      >
        重试
      </button>
    </div>
  </div>
</template>
