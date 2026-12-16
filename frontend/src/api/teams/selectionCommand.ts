import { TeamApiError, teamEnvelopeRequest, teamMutate } from './request';
import { teamDecimalId } from './ids';
import type { FrozenTeamSelection, TeamDecimalId, TeamsApi } from './contracts';

type AccountQuerySpec = Parameters<TeamsApi['freezeAccountSelection']>[1];

interface BulkSelectionReceipt {
  id: TeamDecimalId;
  state: 'preparing' | 'ready' | 'failed';
  selection_revision: number | null;
  target_count: number | null;
  error_code?: string | null;
}

function abortSelectionWait(signal?: AbortSignal): void {
  if (signal?.aborted) throw new DOMException('名单准备已取消', 'AbortError');
}

function waitForSelection(signal?: AbortSignal): Promise<void> {
  abortSelectionWait(signal);
  return new Promise((resolve, reject) => {
    const finish = () => {
      signal?.removeEventListener('abort', abort);
      resolve();
    };
    const timer = setTimeout(finish, 750);
    const abort = () => {
      clearTimeout(timer);
      signal?.removeEventListener('abort', abort);
      reject(new DOMException('名单准备已取消', 'AbortError'));
    };
    signal?.addEventListener('abort', abort, { once: true });
  });
}

function frozenSelection(data: BulkSelectionReceipt): FrozenTeamSelection {
  if (
    !Number.isSafeInteger(data.selection_revision) ||
    Number(data.selection_revision) < 1 ||
    !Number.isSafeInteger(data.target_count) ||
    Number(data.target_count) < 0
  ) {
    throw new TeamApiError('名单响应缺少有效的修订号或目标数量，请重新准备名单', 502, {
      code: 'selection_response_invalid',
    });
  }
  return {
    selection_id: teamDecimalId(data.id, '快照选择 ID'),
    selection_revision: data.selection_revision as number,
    matched_count: data.target_count as number,
  };
}

export async function freezeTeamAccountSelection(
  teamId: TeamDecimalId,
  query: AccountQuerySpec,
  signal?: AbortSignal,
): Promise<FrozenTeamSelection> {
  const id = teamDecimalId(teamId, 'Team ID');
  let data = await teamMutate<BulkSelectionReceipt>(
    `freeze_team_join_selection:${id}`,
    'POST',
    '/api/bulk/selections',
    {
      operation: { key: 'team_join', version: 1 },
      source: { kind: 'query', query },
      parameters: { team_id: id },
    },
    signal,
  );
  const selectionId = teamDecimalId(data.id, '快照选择 ID');
  while (data.state === 'preparing') {
    await waitForSelection(signal);
    data = await teamEnvelopeRequest<BulkSelectionReceipt>(`/api/bulk/selections/${selectionId}`, {
      signal,
    });
  }
  abortSelectionWait(signal);
  if (data.state === 'failed') {
    throw new TeamApiError('名单准备失败，请调整筛选条件后重试', 422, {
      code: data.error_code || 'selection_preparation_failed',
      details: { selection_id: selectionId },
    });
  }
  if (data.state !== 'ready') {
    throw new TeamApiError('名单返回了无法识别的准备状态，请重新准备名单', 502, {
      code: 'selection_response_invalid',
    });
  }
  return frozenSelection(data);
}
