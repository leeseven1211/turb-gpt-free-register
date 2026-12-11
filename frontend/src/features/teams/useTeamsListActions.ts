import { ref } from 'vue';
import type { TeamsApi } from '../../api/teams';
import type { TeamDTO, TeamDecimalId, TeamsHostCallbacks } from './contracts';
import { teamDisplayName } from './statusLabels';
import type { useTeamsList } from './useTeamsList';

export function useTeamsListActions(
  props: { api: TeamsApi; callbacks: TeamsHostCallbacks },
  list: ReturnType<typeof useTeamsList>,
) {
  const bulkSyncing = ref(false);
  const syncingIds = ref<Set<TeamDecimalId>>(new Set());
  async function handleSyncOne(team: TeamDTO): Promise<void> {
    if (syncingIds.value.has(team.id)) return;
    const next = new Set(syncingIds.value);
    next.add(team.id);
    syncingIds.value = next;
    try {
      const res = await props.api.syncTeam(team.id);
      props.callbacks.notify(
        res.reused
          ? `工作区「${teamDisplayName(team)}」已有进行中的同步任务`
          : `已启动工作区「${teamDisplayName(team)}」同步`,
      );
      await list.fetchList({ silent: true, includeFacets: false });
    } catch (err) {
      props.callbacks.notify(err instanceof Error ? err.message : '同步工作区提交失败');
    } finally {
      const cleaned = new Set(syncingIds.value);
      cleaned.delete(team.id);
      syncingIds.value = cleaned;
    }
  }

  async function handleBulkSync(): Promise<void> {
    const ids = [...list.selectedIds.value];
    if (!ids.length || bulkSyncing.value) return;
    bulkSyncing.value = true;
    try {
      const res = await props.api.syncTeamsBulk(ids);
      props.callbacks.notify(
        `批量同步已受理：排队 ${res.accepted_count - res.reused_count}，复用 ${res.reused_count}，跳过 ${res.skipped_count}`,
      );
      list.clearSelection();
      await list.fetchList({ silent: true, includeFacets: false });
    } catch (err) {
      props.callbacks.notify(err instanceof Error ? err.message : '批量同步提交失败');
    } finally {
      bulkSyncing.value = false;
    }
  }

  return { bulkSyncing, syncingIds, handleSyncOne, handleBulkSync };
}
