import { onScopeDispose, ref, watch } from 'vue';
import { useTeamVisibility } from './useTeamVisibility';

type Poll = () => Promise<void> | void;

export interface UseTeamPollingOptions {
  /** 当前页面或页签是否处于可见状态。 */
  visible: () => boolean;
  /** 是否存在需要持续轮询的活跃任务。 */
  shouldPoll: () => boolean;
  /** 轮询触发回调。 */
  onPoll: Poll;
  /** 轮询间隔（毫秒），默认 3000ms。 */
  intervalMs?: number;
  /** 恢复时可执行专门的轮询，或在已有恢复读取时等待下一轮。 */
  onResume?: Poll | false;
}

export interface UseTeamPollingHandle {
  isPolling: ReturnType<typeof ref<boolean>>;
  triggerNow: () => Promise<void>;
  stop: () => void;
}

/**
 * 可见性感知的 Team 定时轮询：
 * - 仅当 `visible() && !document.hidden && shouldPoll()` 为真时维持 `setTimeout` 循环
 * - 页面切走或标签页隐藏时立即清除定时器
 * - 默认在恢复可见时立即刷新，可按调用方需要延至下一轮间隔
 */
export function useTeamPolling(options: UseTeamPollingOptions): UseTeamPollingHandle {
  const intervalMs = Math.max(500, options.intervalMs ?? 3000);
  const isPolling = ref(false);
  const visible = useTeamVisibility(options.visible);
  const hiddenEpoch = ref(0);

  let timerId: ReturnType<typeof setTimeout> | undefined;
  let inFlight = false;
  let disposed = false;
  let cycleEpoch = 0;
  let pendingPoll: { epoch: number; poll: Poll } | undefined;

  function clearTimer(): void {
    if (timerId !== undefined) {
      clearTimeout(timerId);
      timerId = undefined;
    }
    isPolling.value = false;
  }

  function canRun(): boolean {
    return !disposed && visible.value && options.shouldPoll();
  }

  function scheduleNext(epoch: number): void {
    clearTimer();
    if (!canRun() || epoch !== cycleEpoch) return;
    isPolling.value = true;
    timerId = setTimeout(() => {
      timerId = undefined;
      if (!canRun() || epoch !== cycleEpoch) {
        isPolling.value = false;
        return;
      }
      void executePoll(epoch);
    }, intervalMs);
  }

  async function executePoll(epoch: number, poll = options.onPoll): Promise<void> {
    if (!canRun() || epoch !== cycleEpoch) return;
    if (inFlight) {
      pendingPoll = { epoch, poll };
      return;
    }
    inFlight = true;
    isPolling.value = true;
    try {
      await poll();
    } finally {
      inFlight = false;
      const pending = pendingPoll;
      pendingPoll = undefined;
      if (pending?.epoch === cycleEpoch && canRun()) {
        void executePoll(pending.epoch, pending.poll);
      } else if (canRun()) {
        if (timerId === undefined) scheduleNext(cycleEpoch);
      } else {
        isPolling.value = false;
      }
    }
  }

  async function triggerNow(poll?: Poll): Promise<void> {
    clearTimer();
    cycleEpoch += 1;
    const epoch = cycleEpoch;
    await executePoll(epoch, poll);
  }

  function stop(): void {
    pendingPoll = undefined;
    cycleEpoch += 1;
    clearTimer();
  }

  function syncState(becameVisible: boolean): void {
    if (!canRun()) {
      stop();
      return;
    }
    if (becameVisible) {
      if (options.onResume === false) scheduleNext(cycleEpoch);
      else void triggerNow(options.onResume);
      return;
    }
    if (timerId === undefined && !inFlight) {
      scheduleNext(cycleEpoch);
    }
  }

  watch(visible, active => {
    if (active) return;
    stop();
    hiddenEpoch.value += 1;
  }, { flush: 'sync' });
  watch(
    [visible, hiddenEpoch, () => options.shouldPoll()],
    ([active, epoch], [previouslyActive, previousEpoch]) => {
      const resumed = active && (previouslyActive === false || (previousEpoch !== undefined && previousEpoch !== epoch));
      syncState(resumed);
    },
    { immediate: true },
  );

  onScopeDispose(() => {
    disposed = true;
    stop();
  });

  return {
    isPolling,
    triggerNow,
    stop,
  };
}
