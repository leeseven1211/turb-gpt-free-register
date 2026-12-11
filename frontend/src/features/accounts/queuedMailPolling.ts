import type {AccountQueuedDependencies} from './queuedActions';
import type {AccountActionContext} from './useAccounts';
import type {AccountActionDependencies} from './actions';

const mailReadLimit = 30;
const offscreenFacetReadInterval = 10;

export function createQueuedMailPolling(
  base: Pick<AccountActionDependencies, 'schedule'>,
  deps: Pick<AccountQueuedDependencies, 'clearScheduled' | 'getRowSnapshot' | 'pollStatuses' | 'refresh'>,
  active: (generation: number) => boolean,
  updateAfterAccepted: (update: () => unknown, current: () => boolean) => Promise<void>,
) {
  const waits = new Set<() => void>();
  let mailReads: {generation: number; targets: Set<{ids: number[]; attempts: number}>} | undefined;

  function stopWaiting() {
    for (const stop of [...waits]) stop();
  }

  function wait(generation: number): Promise<boolean> {
    if (!active(generation)) return Promise.resolve(false);
    return new Promise(resolve => {
      let handle: unknown;
      const stop = () => {deps.clearScheduled(handle); waits.delete(stop); resolve(false);};
      waits.add(stop);
      handle = base.schedule(() => {waits.delete(stop); resolve(active(generation));}, 1500);
    });
  }

  async function readResults(ids: number[], context: AccountActionContext, generation: number): Promise<void> {
    const target = {ids, attempts: 0};
    if (mailReads?.generation === generation) {
      if (ids.length) mailReads.targets.add(target);
      return;
    }
    const pendingReads = {generation, targets: new Set(ids.length ? [target] : [])};
    mailReads = pendingReads;
    let round = 0, lastFacetReadRound = 0;
    try {
      await deps.pollStatuses(context);
      while (pendingReads.targets.size && await wait(generation)) {
        // 只处理本次读取开始前已获受理的账号，避免把新增账号的旧状态当成扫描结果。
        const targets = [...pendingReads.targets];
        const read = await deps.pollStatuses(context);
        if (!active(generation)) return;
        ++round;
        let hasOffscreenTargets = false;
        for (const target of targets) {
          const visibleRows = read ? target.ids.map(id => deps.getRowSnapshot(String(id))).filter(row => row != null) : [];
          if (read && !visibleRows.length) hasOffscreenTargets = true;
          const finished = visibleRows.length > 0 && visibleRows.every(row => {
            const status = row.deactivation_mail_scan_status;
            return typeof status === 'string' && status !== '' && status !== 'queued' && status !== 'running';
          });
          if (++target.attempts >= mailReadLimit || finished) pendingReads.targets.delete(target);
        }
        // 当前页确认看不到整组目标时，所有批次共用一次低频的权威分面补读。
        if (hasOffscreenTargets && (round - lastFacetReadRound >= offscreenFacetReadInterval || !pendingReads.targets.size)) {
          lastFacetReadRound = round;
          await updateAfterAccepted(() => deps.refresh(context), () => active(generation));
        }
      }
    } finally { if (mailReads === pendingReads) mailReads = undefined; }
  }

  return {readResults, stopWaiting};
}
