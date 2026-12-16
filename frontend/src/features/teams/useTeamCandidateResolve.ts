import { ref, type ComputedRef } from 'vue';
import { TeamApiError } from '../../api/teams';
import type { TeamCandidateDTO, TeamDecimalId } from './contracts';
import {
  isAbortError,
  rowReasonText,
  type CandidateResolveSummary,
  type TeamCandidatePickerProps,
} from './teamCandidatePickerState';

export function useTeamCandidateResolve(
  props: TeamCandidatePickerProps,
  isActiveDialog: ComputedRef<boolean>,
  addSelection: (id: TeamDecimalId, email: string | null) => void,
  onNotify: (message: string) => void,
) {
  const showPastePanel = ref(false);
  const pasteText = ref('');
  const resolving = ref(false);
  const resolveError = ref('');
  const resolveSummary = ref<CandidateResolveSummary | null>(null);

  let resolveController: AbortController | null = null;

  async function resolvePastedValues() {
    const teamId = props.team?.id;
    if (!isActiveDialog.value || !teamId || resolving.value) return;
    const values = pasteText.value
      .split(/[\r\n,;，；\t ]+/)
      .map((item) => item.trim())
      .filter(Boolean);
    if (!values.length) {
      resolveError.value = '请先粘贴邮箱地址或本地账号 ID';
      return;
    }

    if (resolveController) resolveController.abort();
    const controller = new AbortController();
    resolveController = controller;
    resolving.value = true;
    resolveError.value = '';

    const isCurrent = () =>
      resolveController === controller && isActiveDialog.value && props.team?.id === teamId;
    try {
      const res = await props.api.resolveCandidates(teamId, values, controller.signal);
      if (!isCurrent()) return;

      let matchedSelectable = 0;
      const matchedIneligible: Array<{
        email: string;
        account_id: string;
        reason: string;
      }> = [];

      const notFound: string[] = [];
      const ambiguous: Array<{ input: string; candidates: TeamCandidateDTO[] }> = [];
      for (const item of res.items) {
        if (item.match_status === 'not_found') {
          notFound.push(item.input);
        } else if (item.match_status === 'ambiguous') {
          ambiguous.push({ input: item.input, candidates: item.candidates });
        } else {
          for (const row of item.candidates) {
            if (!row.disabled) {
              addSelection(row.account.id, row.account.email);
              matchedSelectable++;
            } else {
              matchedIneligible.push({
                email: row.account.email || `#${row.account.id}`,
                account_id: row.account.id,
                reason: rowReasonText(row),
              });
            }
          }
        }
      }
      resolveSummary.value =
        matchedIneligible.length || notFound.length || ambiguous.length
          ? { matchedIneligible, notFound, ambiguous }
          : null;

      if (matchedSelectable > 0) {
        onNotify(`已解析并勾选 ${matchedSelectable} 个可选账号`);
      } else if (!resolveSummary.value) {
        onNotify('没有可勾选的账号');
      }
    } catch (err) {
      if (!isCurrent() || isAbortError(err)) return;
      resolveError.value =
        err instanceof TeamApiError ? err.message : err instanceof Error ? err.message : '解析输入账号失败';
    } finally {
      if (resolveController === controller) {
        resolveController = null;
        resolving.value = false;
      }
    }
  }

  function abortResolve() {
    resolveController?.abort();
    resolveController = null;
    resolving.value = false;
  }

  function resetResolve() {
    abortResolve();
    showPastePanel.value = false;
    pasteText.value = '';
    resolveError.value = '';
    resolveSummary.value = null;
  }

  return {
    showPastePanel,
    pasteText,
    resolving,
    resolveError,
    resolveSummary,
    resolvePastedValues,
    abortResolve,
    resetResolve,
  };
}
