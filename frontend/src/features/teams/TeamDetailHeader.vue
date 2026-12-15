<script setup lang="ts">
import type { TeamDTO, TeamDetailResponse, TeamsHostCallbacks } from './contracts';
import {
  teamDisplayName,
  teamAvailabilityTone,
  teamAvailabilityLabel,
  teamAvailabilityReason,
  teamRoleTone,
  teamRoleLabel,
  workspaceAvatarHue,
  workspaceInitials,
  type BadgeTone,
} from './statusLabels';
import type { formatSeatLimitDisplay } from './statusLabels';
import TeamDetailFacts from './TeamDetailFacts.vue';

defineProps<{
  team: TeamDTO;
  actions: TeamDetailResponse['actions'] | null;
  callbacks: TeamsHostCallbacks;
  permissionVerifiedAt: TeamDetailResponse['permission_verified_at'] | null;
  joinButtonDisabled: boolean;
  joinButtonTitle: string;
  externalInviteAction: TeamDetailResponse['actions']['invite_external'] | undefined;
  externalInviteTitle: string;
  syncDisabled: boolean;
  syncing: boolean;
  reverifying: boolean;
  seatDisplay: ReturnType<typeof formatSeatLimitDisplay> | null;
}>();

const emit = defineEmits<{
  'open-edit': [];
  'open-change-manager': [];
  'open-tasks': [];
  'open-join': [team: TeamDTO];
  'open-external-invite': [team: TeamDTO];
  sync: [];
  reverify: [];
}>();

function badgeClass(tone: BadgeTone): string {
  return `tm-badge--${tone}`;
}
</script>

<template>
  <!-- 头部工作区卡片 -->
  <section class="tm-hero-card" aria-label="工作区详情摘要">
    <div class="tm-hero-top">
      <div class="tm-hero-title-group">
        <div
          class="tm-workspace-avatar tm-workspace-avatar--lg"
          :style="{ '--tm-hue': String(workspaceAvatarHue(team.workspace_id)) }"
          aria-hidden="true"
        >
          {{ workspaceInitials(teamDisplayName(team)) }}
        </div>

        <div class="tm-hero-heading">
          <div class="tm-hero-name-row">
            <h2>{{ teamDisplayName(team) }}</h2>
            <span class="tm-badge" :class="badgeClass(teamAvailabilityTone(team.availability?.status))">
              {{ teamAvailabilityLabel(team.availability?.status) }}
            </span>

            <span
              v-if="team.display_name && team.name && team.display_name !== team.name"
              class="tm-cell-sub"
            >
              原名：{{ team.name }}
            </span>
            <button
              type="button"
              class="tm-btn tm-btn--ghost tm-btn--sm"
              title="编辑工作区备注别名与本地人数上限"
              @click="emit('open-edit')"
            >
              编辑别名与上限
            </button>
          </div>
          <div class="tm-hero-meta-row">
            <span v-if="teamAvailabilityReason(team)" class="tm-availability-reason">{{
              teamAvailabilityReason(team)
            }}</span>
            <span>
              可用性核验：{{
                team.availability?.checked_at
                  ? callbacks.formatDateTime(team.availability.checked_at)
                  : '待核验'
              }}
            </span>
          </div>

          <div class="tm-hero-meta-row">
            <span class="tm-mono">{{ team.workspace_id }}</span>
            <span>·</span>
            <span>
              管理母号：
              <button
                v-if="team.manager_account.id"
                type="button"
                class="tm-link-btn"
                @click="callbacks.openAccountDetail(team.manager_account.id)"
              >
                {{ team.manager_account.email || `#${team.manager_account.id}` }}
              </button>
              <span v-else>{{ team.manager_account.email || '—' }}</span>
            </span>
            <span class="tm-badge" :class="badgeClass(teamRoleTone(team.role))">
              {{ teamRoleLabel(team.role) }}
            </span>
            <span v-if="team.manager_account.archived" class="tm-badge tm-badge--neutral">已归档</span>
            <span>·</span>
            <span>
              权限核验：{{ permissionVerifiedAt ? callbacks.formatDateTime(permissionVerifiedAt) : '待核验' }}
            </span>
          </div>
        </div>
      </div>

      <div class="tm-hero-actions">
        <button
          type="button"
          class="tm-btn tm-btn--primary"
          :disabled="joinButtonDisabled"
          :title="joinButtonTitle"
          @click="emit('open-join', team)"
        >
          加入账号
        </button>
        <button
          type="button"
          class="tm-btn"
          :disabled="!externalInviteAction?.enabled"
          :title="externalInviteTitle"
          @click="emit('open-external-invite', team)"
        >
          邀请外部账号
        </button>
        <button
          type="button"
          class="tm-btn"
          :disabled="syncDisabled"
          title="同步工作区成员、邀请与席位"
          @click="emit('sync')"
        >
          {{
            syncing || team.last_sync_status === 'queued' || team.last_sync_status === 'running'
              ? '同步中…'
              : '同步'
          }}
        </button>
        <details class="tm-inline-menu">
          <summary aria-label="工作区更多操作">···</summary>
          <div class="tm-inline-menu__panel">
            <button type="button" @click="emit('open-tasks')">查看相关任务</button>
            <button type="button" @click="emit('open-edit')">设置别名与人数上限</button>
            <button type="button" @click="emit('open-change-manager')">更换管理母号</button>
            <button
              type="button"
              :disabled="reverifying || (actions ? !actions.reverify.enabled : false)"
              @click="emit('reverify')"
            >
              {{ reverifying ? '权限核验提交中…' : '重新核验权限' }}
            </button>
          </div>
        </details>
      </div>
    </div>

    <TeamDetailFacts :team="team" :callbacks="callbacks" :seat-display="seatDisplay" />
  </section>
</template>
