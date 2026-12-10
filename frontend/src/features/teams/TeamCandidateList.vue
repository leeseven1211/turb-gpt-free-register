<script setup lang="ts">
import type { TeamCandidateDTO, TeamDecimalId } from './contracts';
import { badgeFor, rowReasonText } from './teamCandidatePickerState';

defineProps<{
  items: TeamCandidateDTO[];
  loading: boolean;
  loadError: string;
  page: number;
  total: number;
  totalPages: number;
  selectedSet: ReadonlySet<TeamDecimalId>;
  selectableOnPage: TeamCandidateDTO[];
  allPageSelectableChecked: boolean;
}>();

const emit = defineEmits<{
  retry: [];
  toggleCandidate: [accountId: TeamDecimalId, email: string | null, selectable: boolean];
  toggleSelectAllPage: [];
  goPage: [page: number];
}>();
</script>

<template>
  <div v-if="loadError" class="tm-banner tm-banner--danger" role="alert">
    <div class="tm-banner__copy">{{ loadError }}</div>
    <button type="button" class="tm-btn tm-btn--sm" @click="emit('retry')">重试</button>
  </div>

  <!-- 候选账号列表 -->
  <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12px;">
    <button
      type="button"
      class="tm-link-btn"
      :disabled="!selectableOnPage.length"
      @click="emit('toggleSelectAllPage')"
    >
      {{ allPageSelectableChecked ? '取消勾选本页可选' : `全选本页可选 (${selectableOnPage.length})` }}
    </button>
    <span class="tm-field__hint tm-tabular">
      共 {{ total }} 条候选 · 第 {{ page }} / {{ totalPages }} 页
    </span>
  </div>

  <div class="tm-candidate-list" :aria-busy="loading">
    <div
      v-if="loading && !items.length"
      style="padding: 24px; text-align: center; color: var(--ui-color-text-secondary);"
    >
      正在加载候选账号…
    </div>
    <div
      v-else-if="!items.length"
      style="padding: 24px; text-align: center; color: var(--ui-color-text-secondary);"
    >
      当前筛选条件下暂无候选账号，可放宽筛选或使用批量粘贴。
    </div>
    <label
      v-for="row in items"
      :key="row.account.id"
      class="tm-candidate-row"
      :class="{ 'is-disabled': row.disabled }"
    >
      <div class="tm-candidate-row__left" style="min-width: 0; flex: 1;">
        <input
          type="checkbox"
          :checked="selectedSet.has(row.account.id)"
          :disabled="row.disabled"
          @change="emit('toggleCandidate', row.account.id, row.account.email, !row.disabled)"
        />
        <div class="tm-cell-stack" style="min-width: 0;">
          <div class="tm-cell-primary" style="flex-wrap: wrap;">
            <span>{{ row.account.email }}</span>
            <span class="tm-mono" style="color: var(--ui-color-text-muted);">#{{ row.account.id }}</span>
            <span v-if="row.account.archived" class="tm-badge tm-badge--neutral">已归档</span>
            <span v-if="row.has_access_token" class="tm-badge tm-badge--success">Token</span>
            <span v-if="row.has_password" class="tm-badge tm-badge--neutral">密码</span>
            <span v-if="row.totp_enabled" class="tm-badge tm-badge--neutral">2FA</span>
            <span v-if="row.email_status === 'invalid'" class="tm-badge tm-badge--danger">邮箱失效</span>
          </div>
          <div
            v-if="row.disabled || row.other_teams.length"
            class="tm-cell-sub"
          >
            {{ rowReasonText(row) }}
          </div>
        </div>
      </div>

      <div style="display: flex; align-items: center; gap: 6px; flex: none;">
        <span
          v-if="row.category === 'another_team' && row.other_teams.length"
          class="tm-badge tm-badge--warning"
        >
          {{ row.other_teams.map(team => team.display_name || team.name || team.workspace_id).join('、') }}
        </span>
        <span
          class="tm-badge"
          :class="`tm-badge--${badgeFor(row.category).tone}`"
        >
          {{ badgeFor(row.category).label }}
        </span>
      </div>
    </label>
  </div>

  <!-- 分页 -->
  <div
    v-if="totalPages > 1"
    style="display: flex; align-items: center; justify-content: flex-end; gap: 8px;"
  >
    <button
      type="button"
      class="tm-btn tm-btn--sm"
      :disabled="page <= 1 || loading"
      @click="emit('goPage', page - 1)"
    >
      上一页
    </button>
    <span class="tm-field__hint tm-tabular">{{ page }} / {{ totalPages }}</span>
    <button
      type="button"
      class="tm-btn tm-btn--sm"
      :disabled="page >= totalPages || loading"
      @click="emit('goPage', page + 1)"
    >
      下一页
    </button>
  </div>
</template>
