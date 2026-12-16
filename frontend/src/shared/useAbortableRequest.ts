import { getCurrentScope, onScopeDispose } from 'vue';

export interface RequestHandle {
  generation: number;
  signal: AbortSignal;
  isCurrent: () => boolean;
  finish: () => void;
}

export interface AbortableRequestController {
  start: () => RequestHandle;
  cancel: () => void;
  finish: (generation: number) => void;
  isCurrent: (generation: number) => boolean;
  active: () => boolean;
}

/**
 * 管理单个逻辑请求通道的 AbortController 与代际令牌，确保新请求或取消会中止并淘汰旧请求。
 */
export function useAbortableRequest(): AbortableRequestController {
  let generation = 0;
  let controller: AbortController | undefined;

  function cancel(): void {
    generation += 1;
    const current = controller;
    controller = undefined;
    current?.abort();
  }

  function finish(id: number): void {
    if (id === generation) controller = undefined;
  }

  function isCurrent(id: number): boolean {
    return id === generation;
  }

  function start(): RequestHandle {
    cancel();
    const id = generation;
    const next = new AbortController();
    controller = next;
    return {
      generation: id,
      signal: next.signal,
      isCurrent: () => isCurrent(id),
      finish: () => finish(id),
    };
  }

  if (getCurrentScope()) onScopeDispose(cancel);

  return {
    start,
    cancel,
    finish,
    isCurrent,
    active: () => Boolean(controller && !controller.signal.aborted),
  };
}
