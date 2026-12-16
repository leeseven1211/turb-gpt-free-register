import {
  useAbortableRequest,
  type AbortableRequestController,
  type RequestHandle,
} from '../../shared/useAbortableRequest';

export type BulkDetailRequest = RequestHandle;

const requestKinds = ['detail', 'targets', 'report', 'rounds'] as const;

export function createBulkDetailRequests(onAbort: (kind: string) => void) {
  let disposed = false;
  const requests = new Map<string, AbortableRequestController>(
    requestKinds.map((kind) => [kind, useAbortableRequest()]),
  );

  function controllerFor(kind: string): AbortableRequestController {
    let controller = requests.get(kind);
    if (!controller) {
      controller = useAbortableRequest();
      requests.set(kind, controller);
    }
    return controller;
  }

  function begin(kind: string): BulkDetailRequest {
    const controller = controllerFor(kind);
    const request = controller.start();
    if (disposed) controller.cancel();
    return request;
  }

  function valid(kind: string, request: BulkDetailRequest): boolean {
    return !disposed && controllerFor(kind).isCurrent(request.generation) && !request.signal.aborted;
  }

  function abort(...kinds: string[]) {
    for (const kind of kinds) {
      controllerFor(kind).cancel();
      onAbort(kind);
    }
  }

  function dispose() {
    disposed = true;
    abort(...requestKinds);
  }

  return {
    isDisposed: () => disposed,
    begin,
    valid,
    abort,
    dispose,
  };
}

export type BulkDetailRequestTracker = ReturnType<typeof createBulkDetailRequests>;
