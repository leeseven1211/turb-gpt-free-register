<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type { TeamsApi } from '../../api/teams';
import TeamInvitationsTab from './TeamInvitationsTab.vue';
import TeamMembersTab from './TeamMembersTab.vue';
import TeamDetailHeader from './TeamDetailHeader.vue';
import TeamDetailNotices from './TeamDetailNotices.vue';
import type { TeamDTO, TeamDecimalId, TeamsHostCallbacks } from './contracts';
import { formatNullableCount } from './statusLabels';
import { useTeamDetailQuery } from './useTeamDetailQuery';
import { useTeamDetailTasks } from './useTeamDetailTasks';
import { useTeamVisibility } from './useTeamVisibility';

const props = defineProps<{
  api: TeamsApi;
  teamId: TeamDecimalId;
  section: 'members' | 'invitations';
  visible: boolean;
  callbacks: TeamsHostCallbacks;
  joinRequestId?: string;
}>();

const emit = defineEmits<{
  back: [];
  'update:section': [section: 'members' | 'invitations'];
  'open-edit': [team: TeamDTO];
  'open-change-manager': [team: TeamDTO];
  'open-join': [team: TeamDTO];
  'open-external-invite': [team: TeamDTO];
  'team-loaded': [team: TeamDTO];
  'clear-join-request': [];
}>();

const rootRef = ref<HTMLElement | null>(null);
const membersTabRef = ref<InstanceType<typeof TeamMembersTab> | null>(null);
const invitationsTabRef = ref<InstanceType<typeof TeamInvitationsTab> | null>(null);
const visible = useTeamVisibility(() => props.visible);
const visibilityEpoch = ref(0);
const query = useTeamDetailQuery(
  props,
  () => visible.value,
  (team) => emit('team-loaded', team),
);
const {
  loading,
  error,
  team,
  actions,
  permissionVerifiedAt,
  showPermissionBanner,
  permissionBannerMessage,
  joinButtonDisabled,
  joinButtonTitle,
  externalInviteAction,
  externalInviteTitle,
  seatDisplay,
  fetchDetail,
} = query;
const tasks = useTeamDetailTasks(props, {
  query,
  closeMenus,
  visible: () => visible.value,
  refreshMembers: (options) => membersTabRef.value?.refresh(options),
});
const {
  syncing,
  reverifying,
  trackedTasks,
  syncDisabled,
  handleSync,
  handleReverify,
  handleOpenTasks,
  handleRoleChangeAccepted,
  handleMemberLeaveAccepted,
  handleMemberRemoveAccepted,
} = tasks;

function closeMenus(): void {
  const root = rootRef.value;
  if (!root) return;
  root.querySelectorAll<HTMLDetailsElement>('details.tm-inline-menu[open]').forEach((el) => {
    el.open = false;
  });
}

function handleDocumentClick(event: MouseEvent): void {
  const target = event.target instanceof Element ? event.target : null;
  if (!target?.closest('details.tm-inline-menu')) {
    closeMenus();
  }
}

function handleOpenEdit(): void {
  if (!team.value) return;
  closeMenus();
  emit('open-edit', team.value);
}

function handleOpenChangeManager(): void {
  if (!team.value) return;
  closeMenus();
  emit('open-change-manager', team.value);
}

function refreshAll(): void {
  void fetchDetail({ silent: false });
  if (props.section === 'members') {
    membersTabRef.value?.refresh();
  } else {
    invitationsTabRef.value?.refresh();
  }
}

watch(
  [() => props.teamId, visible, visibilityEpoch],
  ([teamId, active], [previousTeamId]) => {
    if (teamId !== previousTeamId) {
      query.clearSnapshot();
      tasks.resetTasks();
      query.clearError();
    }
    if (active) void fetchDetail();
  },
  { immediate: true },
);

onMounted(() => {
  document.addEventListener('click', handleDocumentClick);
});

watch(
  visible,
  (active) => {
    if (active) return;
    query.abortDetail();
    tasks.abortTasks();
    visibilityEpoch.value += 1;
  },
  { flush: 'sync' },
);

onBeforeUnmount(() => {
  query.abortDetail();
  tasks.abortTasks();
  document.removeEventListener('click', handleDocumentClick);
});

defineExpose({
  refresh: (options?: { silent?: boolean }) => fetchDetail(options),
  refreshAll,
  updateTeamSnapshot: query.updateTeamSnapshot,
});
</script>

<template>
  <div ref="rootRef" class="tm-root">
    <!-- 顶部返回条 -->
    <nav class="tm-detail-nav" aria-label="Team 详情导航">
      <button type="button" class="tm-back-btn" @click="emit('back')">← 返回工作区列表</button>
      <button type="button" class="tm-btn tm-btn--ghost tm-btn--sm" :disabled="loading" @click="refreshAll">
        {{ loading ? '刷新中…' : '刷新详情' }}
      </button>
    </nav>

    <TeamDetailNotices
      placement="summary"
      :team="team"
      :error="error"
      :actions="actions"
      :callbacks="callbacks"
      :sync-disabled="syncDisabled"
      :reverifying="reverifying"
      :show-permission-banner="showPermissionBanner"
      :permission-banner-message="permissionBannerMessage"
      :tracked-tasks="trackedTasks"
      @retry="void fetchDetail()"
      @sync="void handleSync()"
      @reverify="void handleReverify()"
      @open-change-manager="handleOpenChangeManager"
    />

    <TeamDetailHeader
      v-if="team"
      :team="team"
      :actions="actions"
      :callbacks="callbacks"
      :permission-verified-at="permissionVerifiedAt"
      :join-button-disabled="joinButtonDisabled"
      :join-button-title="joinButtonTitle"
      :external-invite-action="externalInviteAction"
      :external-invite-title="externalInviteTitle"
      :sync-disabled="syncDisabled"
      :syncing="syncing"
      :reverifying="reverifying"
      :seat-display="seatDisplay"
      @open-edit="handleOpenEdit"
      @open-change-manager="handleOpenChangeManager"
      @open-tasks="handleOpenTasks"
      @open-join="emit('open-join', $event)"
      @open-external-invite="emit('open-external-invite', $event)"
      @sync="void handleSync()"
      @reverify="void handleReverify()"
    />

    <!-- 加载占位 -->
    <section v-else-if="loading" class="tm-hero-card" aria-busy="true">
      <div class="ui-table-state" style="min-height: 120px">
        <span class="ui-spinner" aria-hidden="true"></span>
        <strong>正在加载工作区详情…</strong>
      </div>
    </section>

    <!-- 分段页签栏 -->
    <div class="tm-tabs-bar" role="tablist" aria-label="工作区详情页签">
      <div class="tm-tabs">
        <button
          type="button"
          role="tab"
          class="tm-tab-btn"
          :class="{ 'is-active': section === 'members' }"
          :aria-selected="section === 'members'"
          @click="emit('update:section', 'members')"
        >
          <span>成员</span>
          <span class="tm-tab-count">
            {{ team ? formatNullableCount(team.confirmed_member_count, '待同步') : '—' }}
          </span>
        </button>

        <button
          type="button"
          role="tab"
          class="tm-tab-btn"
          :class="{ 'is-active': section === 'invitations' }"
          :aria-selected="section === 'invitations'"
          @click="emit('update:section', 'invitations')"
        >
          <span>邀请</span>
          <span class="tm-tab-count">
            <template v-if="team">
              {{
                (team.processing_count ?? 0) > 0
                  ? `${formatNullableCount(team.pending_invite_count, '待同步')} · 处理中 ${team.processing_count}`
                  : formatNullableCount(team.pending_invite_count, '待同步')
              }}
            </template>
            <template v-else>—</template>
          </span>
        </button>
      </div>
    </div>

    <!-- 页签内容 -->
    <TeamDetailNotices
      placement="tasks"
      :team="team"
      :error="error"
      :actions="actions"
      :callbacks="callbacks"
      :sync-disabled="syncDisabled"
      :reverifying="reverifying"
      :show-permission-banner="showPermissionBanner"
      :permission-banner-message="permissionBannerMessage"
      :tracked-tasks="trackedTasks"
    />
    <TeamMembersTab
      v-if="section === 'members'"
      ref="membersTabRef"
      :api="api"
      :team-id="teamId"
      :team="team"
      :visible="visible && section === 'members'"
      :callbacks="callbacks"
      @role-change-accepted="handleRoleChangeAccepted"
      @member-leave-accepted="handleMemberLeaveAccepted"
      @member-remove-accepted="handleMemberRemoveAccepted"
    />

    <TeamInvitationsTab
      v-else
      ref="invitationsTabRef"
      :api="api"
      :team-id="teamId"
      :visible="visible && section === 'invitations'"
      :callbacks="callbacks"
      :join-request-id="joinRequestId"
      @refresh-team="void fetchDetail({ silent: true })"
      @clear-join-request="emit('clear-join-request')"
    />
  </div>
</template>
