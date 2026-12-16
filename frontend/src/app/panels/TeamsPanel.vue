<script setup lang="ts">
import { createTeamsApi } from '../../api/teams';
import { formatDateTime } from '../../shared/time';
import { notifyToast } from '../../shared/toast';
import type { AppCoordinator } from '../appCoordinator';
import type { TeamsDomainHandle } from '../domainContracts';
import type { ConsoleNavigation } from '../navigation';
import LazyDomainHost from './LazyDomainHost.vue';

const props = defineProps<{
  coordinator: AppCoordinator;
  nav: ConsoleNavigation;
}>();

const loadComponent = () => import('../../features/teams/TeamsPageShell.vue');
const domainProps = {
  api: createTeamsApi(),
  initialNavigation: { view: 'list' as const },
  initialVisible: false,
  callbacks: {
    notify: (message: string, options?: Parameters<typeof notifyToast>[1]) => notifyToast(message, options),
    formatDateTime: (value: unknown) => (value ? formatDateTime(value) : '—'),
    openTask: (taskId: string, runId?: string | null) =>
      void props.coordinator.openTasks({ taskId, runId: runId || null }),
    openTasksForTeam: (teamId: string | number) =>
      void props.coordinator.openTasks({ filters: { team_id: String(teamId) } }),
    openAccountDetail: (accountId: string | number) => props.coordinator.openAccountDetail(String(accountId)),
    openAccountsCandidateMode: (team: { team_id: string | number; effective_name?: string }) =>
      props.coordinator.enterTeamCandidateMode({
        team_id: String(team.team_id),
        effective_name: team.effective_name || '',
      }),
    onNavigation: (navState: Record<string, unknown>, mode: 'push' | 'replace' = 'push') => {
      props.coordinator.restoreTeamsState(navState);
      props.nav.activateTab('teams', true, 'none');
      props.nav.recordNavigationHistory(mode === 'replace' ? 'replace' : 'push');
    },
  },
};

let activeHandle: TeamsDomainHandle | null = null;

function onLoaded(instance: unknown): void {
  const shell = instance as TeamsDomainHandle;
  activeHandle = {
    setVisible: shell.setVisible,
    navigate: shell.navigate,
    navigationState: shell.navigationState,
    openJoinFromAccounts: shell.openJoinFromAccounts,
    closeDialogs: shell.closeDialogs,
    refresh: shell.refresh,
  };
  props.coordinator.registerHandle('teams', activeHandle);
}

function onFailed(error: unknown): void {
  props.coordinator.failHandle('teams', error);
}

function onUnmounted(): void {
  if (activeHandle) {
    props.coordinator.unregisterHandle('teams', activeHandle);
    activeHandle = null;
  }
}
</script>

<template>
  <LazyDomainHost
    title="Team 管理"
    :loader="loadComponent"
    :component-props="domainProps"
    @loaded="onLoaded"
    @failed="onFailed"
    @unmounted="onUnmounted"
  />
</template>
