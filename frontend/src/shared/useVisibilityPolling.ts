import { onScopeDispose, ref, watch, type Ref } from 'vue';
import { useVisibilityGate } from './useVisibilityGate';

export type PollCallback = () => Promise<void> | void;

export interface UseVisibilityPollingOptions {
  /** 当前页面或页签是否处于可见状态。 */
  visible: () => boolean;
  /** 是否存在需要持续轮询的活跃任务；默认始终允许。 */
  shouldPoll?: () => boolean;
  /** 轮询触发回调。 */
  onPoll: PollCallback;
  /** 轮询间隔（毫秒），支持固定值或动态计算，默认 3000ms，最小 500ms。 */
  intervalMs?: number | (() => number);
  /** 恢复可见时执行一次即时轮询（默认），或传入自定义恢复回调 / false 延至下一轮。 */
  onResume?: PollCallback | false;
}

export interface UseVisibilityPollingHandle {
  isPolling: Ref<boolean>;
  triggerNow: (poll?: PollCallback) => Promise<void>;
  stop: () => void;
}

/**
 * 可见性感知的定时轮询：
 * - 仅当 `visible() && !document.hidden && shouldPoll()` 为真时维持 `setTimeout` 循环
 * - 页面切走或标签页隐藏时立即清除定时器并使旧轮次收尾不再重排计时
 * - 默认在恢复可见时立即刷新，也可配置 `onResume: false` 等待下一轮间隔
 */
export function useVisibilityPolling(options: UseVisibilityPollingOptions): UseVisibilityPollingHandle {
  const isPolling = ref(false);
  const visible = useVisibilityGate(options.visible);
  const hiddenEpoch = ref(0);
  const shouldPoll = options.shouldPoll ?? (() => true);

  let timerId: ReturnType<typeof setTimeout> | undefined;
  let inFlight = false;
  let disposed = false;
  let cycleEpoch = 0;
  let pendingPoll: { epoch: number; poll: PollCallback } | undefined;

  function resolveIntervalMs(): number {
    const raw =
      typeof options.intervalMs === 'function' ? options.intervalMs() : (options.intervalMs ?? 3000);
    return Math.max(500, raw);
  }

  function clearTimer(): void {
    if (timerId !== undefined) {
      clearTimeout(timerId);
      timerId = undefined;
    }
    isPolling.value = false;
  }

  function canRun(): boolean {
    return !disposed && visible.value && shouldPoll();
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
    }, resolveIntervalMs());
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

  async function triggerNow(poll?: PollCallback): Promise<void> {
    clearTimer();
    cycleEpoch += 1;
    await executePoll(cycleEpoch, poll);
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

  watch(
    visible,
    (active) => {
      if (active) return;
      stop();
      hiddenEpoch.value += 1;
    },
    { flush: 'sync' },
  );
  watch(
    [visible, hiddenEpoch, () => shouldPoll()],
    ([active, epoch], [previouslyActive, previousEpoch]) => {
      const resumed =
        active && (previouslyActive === false || (previousEpoch !== undefined && previousEpoch !== epoch));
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
