import { computed, ref } from 'vue';
import type { TeamsApi } from '../../api/teams';
import { tasksApi } from '../../api/tasks';
import { sameTaskId } from '../../api/taskIds';
import type { TeamDecimalId, TeamsHostCallbacks, TeamSyncActionResponse } from './contracts';
import { isTeamActivelyRunning, teamDisplayName } from './statusLabels';
import type { useTeamDetailQuery } from './useTeamDetailQuery';
import { useTeamPolling } from './useTeamPolling';

export interface TeamDetailTrackedTask {
  receipt: TeamSyncActionResponse;
  label: string;
  status: string;
  progressError: string;
}

interface TeamDetailTasksProps {
  api: TeamsApi;
  teamId: TeamDecimalId;
  section: 'members' | 'invitations';
  visible: boolean;
  callbacks: TeamsHostCallbacks;
}

interface TeamDetailTasksOptions {
  query: Pick<ReturnType<typeof useTeamDetailQuery>, 'team' | 'actions' | 'fetchDetail'>;
  closeMenus: () => void;
  refreshMembers: (options: { silent?: boolean }) => Promise<boolean> | undefined;
}

export function useTeamDetailTasks(props: TeamDetailTasksProps, options: TeamDetailTasksOptions) {
  const { team, actions, fetchDetail } = options.query;
  const { closeMenus } = options;
  const syncing = ref(false);
  const reverifying = ref(false);
  const trackedTasks = ref<TeamDetailTrackedTask[]>([]);
  const terminalTaskStatuses = new Set(['success', 'partial_success', 'failed', 'stopped', 'cancelled', 'interrupted', 'deactivated', 'unsupported']);
  const hasTrackedTasks = computed(() => trackedTasks.value.some(task => !terminalTaskStatuses.has(task.status)));
  const refreshPending = ref(false);

  let taskController: AbortController | null = null;

  const syncDisabled = computed(() => {
    if (syncing.value || !team.value) return true;
    if (team.value.last_sync_status === 'queued' || team.value.last_sync_status === 'running') return true;
    return actions.value ? !actions.value.sync.enabled : false;
  });

  async function handleSync(): Promise<void> {
    if (!team.value || syncDisabled.value) return;
    syncing.value = true;
    try {
      const res = await props.api.syncTeam(team.value.id);
      trackTask(res, '同步工作区');
      props.callbacks.notify(res.reused ? '当前已有进行中的同步任务，正在追踪进度' : '已启动工作区同步任务');
      await fetchDetail({ silent: true });
    } catch (err) {
      props.callbacks.notify(err instanceof Error ? err.message : '同步任务提交失败');
    } finally {
      syncing.value = false;
    }
  }

  async function handleReverify(): Promise<void> {
    if (!team.value || reverifying.value) return;
    closeMenus();
    reverifying.value = true;
    try {
      const res = await props.api.reverifyTeam(team.value.id);
      trackTask(res, '核验管理权限');
      props.callbacks.notify('已提交管理权限重新核验任务');
      if (res.task_id) {
        await fetchDetail({ silent: true });
      }
    } catch (err) {
      props.callbacks.notify(err instanceof Error ? err.message : '重新核验权限提交失败');
    } finally {
      reverifying.value = false;
    }
  }

  function handleOpenTasks(): void {
    if (!team.value) return;
    closeMenus();
    props.callbacks.openTasksForTeam(team.value.id, teamDisplayName(team.value));
  }

  function trackTask(receipt: TeamSyncActionResponse, label: string): void {
    if (receipt.team_id !== props.teamId) return;
    if (trackedTasks.value.some(task => task.receipt.task_id === receipt.task_id && task.receipt.run_id === receipt.run_id)) return;
    trackedTasks.value = [...trackedTasks.value, {
      receipt, label, status: receipt.status, progressError: '',
    }];
    refreshPending.value = true;
  }

  function handleRoleChangeAccepted(receipt: TeamSyncActionResponse): void {
    trackTask(receipt, '调整成员角色');
    void fetchDetail({ silent: true });
  }

  function handleMemberLeaveAccepted(receipt: TeamSyncActionResponse): void {
    trackTask(receipt, '退出工作区');
    void fetchDetail({ silent: true });
  }

  async function refreshTrackedTasks(): Promise<void> {
    const pending = trackedTasks.value.filter(task => !terminalTaskStatuses.has(task.status));
    if (!pending.length) return;
    taskController?.abort();
    const controller = new AbortController();
    taskController = controller;
    const teamId = props.teamId;
    await Promise.allSettled(pending.map(async tracked => {
      try {
        const result = await tasksApi.detail(tracked.receipt.task_id, controller.signal);
        if (controller.signal.aborted || teamId !== props.teamId) return;
        const run = result.task.runs?.find(item => sameTaskId(item.id, tracked.receipt.run_id));
        const taskMatchesRun = sameTaskId(result.task.last_run_id, tracked.receipt.run_id);
        const status = run?.status || (taskMatchesRun ? result.task.status : null);
        if (status) tracked.status = status;
        tracked.progressError = '';
      } catch (error) {
        if (controller.signal.aborted || teamId !== props.teamId) return;
        tracked.progressError = error instanceof Error ? error.message : '读取任务进度失败';
      }
    }));
    if (taskController === controller) taskController = null;
  }

  useTeamPolling({
    visible: () => props.visible,
    shouldPoll: () => isTeamActivelyRunning(team.value) || hasTrackedTasks.value || refreshPending.value,
    onPoll: async () => {
      const teamId = props.teamId;
      refreshPending.value = true;
      await refreshTrackedTasks();
      if (props.teamId !== teamId) return;
      const detailRefreshed = await fetchDetail({ silent: true });
      let membersRefreshed = true;
      if (props.section === 'members') {
        membersRefreshed = Boolean(await options.refreshMembers({ silent: true }));
      }
      if (props.teamId === teamId) {
        refreshPending.value = !detailRefreshed || !membersRefreshed;
      }
    },
    intervalMs: 3000,
  });

  function resetTasks(): void {
    taskController?.abort();
    trackedTasks.value = [];
    refreshPending.value = false;
  }

  function abortTasks(): void {
    taskController?.abort();
  }

  return {
    syncing,
    reverifying,
    trackedTasks,
    syncDisabled,
    handleSync,
    handleReverify,
    handleOpenTasks,
    handleRoleChangeAccepted,
    handleMemberLeaveAccepted,
    resetTasks,
    abortTasks,
  };
}
