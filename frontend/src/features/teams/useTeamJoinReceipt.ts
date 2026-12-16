import { readTeamJoinReceiptPage } from '../../api/teams/joinReceiptRead';
import { useTeamPolling } from './useTeamPolling';
import { isAbortError, type TeamJoinProps, type TeamJoinState } from './teamJoinState';

export function useTeamJoinReceipt(props: TeamJoinProps, state: TeamJoinState) {
  const {
    isActiveDialog,
    stage,
    receipt,
    receiptItems,
    receiptLoading,
    receiptError,
    receiptPage,
    receiptPageSize,
    receiptTotalPages,
  } = state;
  let receiptController: AbortController | null = null;

  function abortReceipt() {
    if (receiptController) {
      receiptController.abort();
      receiptController = null;
      receiptLoading.value = false;
    }
  }

  async function loadReceiptPage(nextPage: number) {
    if (!isActiveDialog.value || !receipt.value || receiptLoading.value) return;
    if (nextPage < 1 || (receiptItems.value && nextPage > receiptTotalPages.value)) return;
    const teamId = receipt.value.team_id;
    const requestId = receipt.value.id;
    if (receiptController) receiptController.abort();
    const controller = new AbortController();
    receiptController = controller;
    receiptLoading.value = true;
    receiptError.value = '';
    try {
      const res = await readTeamJoinReceiptPage(
        props.api,
        teamId,
        requestId,
        { page: nextPage, pageSize: receiptPageSize.value },
        controller.signal,
      );
      if (controller.signal.aborted || !isActiveDialog.value || receipt.value?.id !== requestId) return;
      receipt.value = res.request;
      receiptItems.value = res;
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) return;
      receiptError.value = err instanceof Error ? err.message : '加载回执明细失败';
    } finally {
      if (receiptController === controller) {
        receiptController = null;
        receiptLoading.value = false;
      }
    }
  }

  useTeamPolling({
    visible: () => isActiveDialog.value && stage.value === 'receipt',
    shouldPoll: () =>
      Boolean(receipt.value && ['preparing', 'queued', 'running', 'waiting'].includes(receipt.value.status)),
    onPoll: () => loadReceiptPage(receiptPage.value),
  });

  return { loadReceiptPage, abortReceipt };
}
