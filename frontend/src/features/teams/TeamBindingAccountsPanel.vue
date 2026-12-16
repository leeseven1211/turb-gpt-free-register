<script setup lang="ts">
import { computed } from 'vue';
import type { LocalAccountOption } from '../../api/teamBindingAccounts';
import type { TeamDecimalId, TeamDTO } from './contracts';

const props = defineProps<{
  searchQuery: string;
  submitting: boolean;
  accountsError: string;
  managerAssociationsLoading: boolean;
  managerAssociationsError: string;
  accountsLoading: boolean;
  accounts: readonly LocalAccountOption[];
  selectedAccountId: TeamDecimalId | null;
  localManagerTeamsByAccountId: Readonly<Record<string, TeamDTO[]>>;
  isProbeRunning: boolean;
  selectedAccount: LocalAccountOption | null;
  isCurrentManager: (account: LocalAccountOption) => boolean;
  teamRoleLabel: (role?: string | null) => string;
}>();

const emit = defineEmits<{
  'update:searchQuery': [value: string];
  scheduleSearch: [];
  fetchAccounts: [];
  clearSearch: [];
  fetchManagerAssociations: [];
  selectAccount: [accountId: TeamDecimalId];
  startProbe: [accountId?: TeamDecimalId];
}>();

const searchQuery = computed({
  get: () => props.searchQuery,
  set: (value: string) => emit('update:searchQuery', value),
});
</script>

<template>
  <!-- 第 1 步：选择管理母号 -->
  <section class="tm-field">
    <div
      style="display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap"
    >
      <span class="tm-field__label">1. 选择管理母号（包含已归档账号）</span>
      <div class="tm-search-box" style="flex: 1 1 260px; max-width: 340px">
        <svg class="tm-search-box__icon" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="11" cy="11" r="7" />
          <path d="m20 20-3.5-3.5" />
        </svg>
        <input
          v-model="searchQuery"
          type="search"
          placeholder="搜索账号邮箱或 #ID…"
          aria-label="搜索管理母号"
          :disabled="submitting"
          @input="emit('scheduleSearch')"
          @keydown.enter.prevent="emit('fetchAccounts')"
        />
        <button
          v-if="searchQuery"
          type="button"
          class="tm-search-box__clear"
          aria-label="清空搜索"
          @click="emit('clearSearch')"
        >
          ×
        </button>
      </div>
    </div>

    <div v-if="accountsError" class="tm-banner tm-banner--danger" role="alert">
      <div class="tm-banner__copy">{{ accountsError }}</div>
      <button type="button" class="tm-btn tm-btn--sm" @click="emit('fetchAccounts')">重试</button>
    </div>

    <div v-if="managerAssociationsLoading" class="tm-field__hint" role="status">
      正在读取本地管理母号关联…
    </div>
    <div v-if="managerAssociationsError" class="tm-banner tm-banner--warning" role="alert">
      <div class="tm-banner__copy">
        读取本地管理母号关联失败：{{ managerAssociationsError }}，暂未取得完整关联。
      </div>
      <button type="button" class="tm-btn tm-btn--sm" @click="emit('fetchManagerAssociations')">
        重试关联读取
      </button>
    </div>

    <div class="tm-candidate-list" style="max-height: 210px" :aria-busy="accountsLoading">
      <div
        v-if="accountsLoading && !accounts.length"
        style="padding: 18px; text-align: center; color: var(--ui-color-text-secondary)"
      >
        正在搜索本地账号…
      </div>
      <div
        v-else-if="!accounts.length"
        style="padding: 18px; text-align: center; color: var(--ui-color-text-secondary)"
      >
        未找到匹配的本地账号，请调整搜索关键字。
      </div>
      <div
        v-for="acc in accounts"
        :key="acc.id"
        class="tm-candidate-row"
        :class="{ 'is-selected': selectedAccountId === acc.id }"
        style="cursor: pointer"
        @click="emit('selectAccount', acc.id)"
      >
        <div class="tm-candidate-row__left" style="min-width: 0; flex: 1">
          <input
            type="radio"
            name="tm_bind_manager_account"
            :checked="selectedAccountId === acc.id"
            :aria-label="`选择母号 ${acc.email}`"
            @change="emit('selectAccount', acc.id)"
          />
          <div class="tm-cell-stack" style="min-width: 0">
            <div class="tm-cell-primary">
              <span>{{ acc.email }}</span>
              <span class="tm-mono" style="color: var(--ui-color-text-muted)">#{{ acc.id }}</span>
              <span v-if="acc.archived" class="tm-badge tm-badge--neutral">已归档</span>
              <span class="tm-badge tm-badge--neutral">{{ acc.account_status }}</span>
              <span v-if="isCurrentManager(acc)" class="tm-badge tm-badge--active">当前母号</span>
            </div>
            <div
              v-if="localManagerTeamsByAccountId[acc.id]?.length"
              class="tm-cell-sub tm-local-manager-associations"
              style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap"
            >
              <span>本地管理母号：</span>
              <span
                v-for="managedTeam in localManagerTeamsByAccountId[acc.id]"
                :key="managedTeam.id"
                class="acc-team-pill"
              >
                {{ managedTeam.display_name || managedTeam.name || managedTeam.workspace_id }}
              </span>
            </div>
            <div
              v-if="acc.team_memberships.length"
              class="tm-cell-sub"
              style="display: flex; align-items: center; gap: 6px; flex-wrap: wrap"
            >
              <span>已关联 Team：</span>
              <span
                v-for="m in acc.team_memberships"
                :key="`${m.team_id}:${m.workspace_id}`"
                class="acc-team-pill"
              >
                {{ m.display_name || m.name || `Team #${m.team_id}` }} · {{ teamRoleLabel(m.role) }}
              </span>
            </div>
          </div>
        </div>
        <button
          type="button"
          class="tm-btn tm-btn--soft tm-btn--sm"
          :disabled="isProbeRunning || submitting"
          @click.stop="emit('startProbe', acc.id)"
        >
          {{ isProbeRunning && selectedAccountId === acc.id ? '探测中…' : '探测并核验工作区' }}
        </button>
      </div>
    </div>

    <div
      v-if="selectedAccount"
      style="display: flex; align-items: center; justify-content: space-between; gap: 8px; padding-top: 2px"
    >
      <span class="tm-field__hint">
        已选账号：<strong>{{ selectedAccount.email }}</strong
        >（#{{ selectedAccount.id }}）
      </span>
      <button
        type="button"
        class="tm-btn tm-btn--primary tm-btn--sm"
        :disabled="isProbeRunning || submitting"
        @click="emit('startProbe')"
      >
        {{ isProbeRunning ? '正在探测工作区…' : '探测并核验工作区' }}
      </button>
    </div>
  </section>
</template>
