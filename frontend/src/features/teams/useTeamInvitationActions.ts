import type { TeamsApi } from '../../api/teams';
import type { TeamInvitationDTO, TeamsHostCallbacks } from './contracts';
import { isInviteOnlyInvitation } from './statusLabels';
import type { useTeamInvitationsList } from './useTeamInvitationsList';

export function useTeamInvitationActions(
  props: { api: TeamsApi; callbacks: TeamsHostCallbacks },
  list: ReturnType<typeof useTeamInvitationsList>,
  refreshTeam: () => void,
) {
  const {
    actingIds,
    bulkBusy,
    trackedRequestId,
    requestActive,
    selectedIds,
    selectedInviteOnlyIds,
    bulkRetryLabel,
    operationScope,
    clearSelection,
    fetchInvitations,
  } = list;
  async function handleContinueRow(row: TeamInvitationDTO): Promise<void> {
    if (isInviteOnlyInvitation(row)) return;
    const scope = operationScope();
    const next = new Set(actingIds.value);
    next.add(row.id);
    actingIds.value = next;
    try {
      const res = await props.api.continueInvitation(scope.teamId, row.id);
      if (!scope.current()) return;
      trackedRequestId.value = res.id;
      requestActive.value = true;
      props.callbacks.notify(
        res.reused
          ? `已复用当前进行中的入组执行（${row.email_snapshot}）`
          : `已受理继续加入（${row.email_snapshot}）`,
      );
      await fetchInvitations({ silent: true, includeFacets: false });
      if (scope.current()) refreshTeam();
    } catch (err) {
      if (!scope.current()) return;
      props.callbacks.notify(err instanceof Error ? err.message : '继续加入提交失败');
    } finally {
      if (scope.current()) {
        const cleaned = new Set(actingIds.value);
        cleaned.delete(row.id);
        actingIds.value = cleaned;
      }
    }
  }

  async function handleRetryRow(row: TeamInvitationDTO): Promise<void> {
    const scope = operationScope();
    const next = new Set(actingIds.value);
    next.add(row.id);
    actingIds.value = next;
    try {
      const res = await props.api.retryInvitation(scope.teamId, row.id);
      if (!scope.current()) return;
      trackedRequestId.value = res.id;
      requestActive.value = true;
      props.callbacks.notify(
        res.reused
          ? `已复用当前活跃执行（${row.email_snapshot}）`
          : isInviteOnlyInvitation(row)
            ? `已受理重新发送邀请（${row.email_snapshot}），由对方自行接受`
            : `已创建重跑任务（${row.email_snapshot}）`,
      );
      await fetchInvitations({ silent: true, includeFacets: false });
      if (scope.current()) refreshTeam();
    } catch (err) {
      if (!scope.current()) return;
      props.callbacks.notify(
        err instanceof Error
          ? err.message
          : isInviteOnlyInvitation(row)
            ? '重试发送提交失败'
            : '重跑提交失败',
      );
    } finally {
      if (scope.current()) {
        const cleaned = new Set(actingIds.value);
        cleaned.delete(row.id);
        actingIds.value = cleaned;
      }
    }
  }

  async function handleBulkContinue(): Promise<void> {
    const ids = [...selectedIds.value];
    if (!ids.length || bulkBusy.value || selectedInviteOnlyIds.value.size) return;
    const scope = operationScope();
    bulkBusy.value = true;
    try {
      const res = await props.api.continueInvitationsBulk(scope.teamId, ids);
      if (!scope.current()) return;
      trackedRequestId.value = res.id;
      requestActive.value = true;
      props.callbacks.notify(`批量继续加入已持久受理 ${res.counts.unique_count} 项，等待后台逐项处理`);
      clearSelection();
      await fetchInvitations({ silent: true, includeFacets: false });
      if (scope.current()) refreshTeam();
    } catch (err) {
      if (!scope.current()) return;
      props.callbacks.notify(err instanceof Error ? err.message : '批量继续加入失败');
    } finally {
      if (scope.current()) bulkBusy.value = false;
    }
  }

  async function handleBulkRetry(): Promise<void> {
    const ids = [...selectedIds.value];
    if (!ids.length || bulkBusy.value) return;
    const operationLabel = bulkRetryLabel.value;
    const onlyInvites = selectedInviteOnlyIds.value.size === ids.length;
    const scope = operationScope();
    bulkBusy.value = true;
    try {
      const res = await props.api.retryInvitationsBulk(scope.teamId, ids);
      if (!scope.current()) return;
      trackedRequestId.value = res.id;
      requestActive.value = true;
      props.callbacks.notify(
        `${operationLabel}已持久受理 ${res.counts.unique_count} 项，${onlyInvites ? '由对方自行接受邀请' : '等待后台逐项处理'}`,
      );
      clearSelection();
      await fetchInvitations({ silent: true, includeFacets: false });
      if (scope.current()) refreshTeam();
    } catch (err) {
      if (!scope.current()) return;
      props.callbacks.notify(err instanceof Error ? err.message : `${operationLabel}失败`);
    } finally {
      if (scope.current()) bulkBusy.value = false;
    }
  }

  return { handleContinueRow, handleRetryRow, handleBulkContinue, handleBulkRetry };
}
