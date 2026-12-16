import { describe, expect, it } from 'vitest';
import { effectScope } from 'vue';
import { useAbortableRequest } from './useAbortableRequest';

describe('useAbortableRequest', () => {
  it('aborts prior signal when starting a new request and invalidates on cancel/dispose', () => {
    const scope = effectScope();
    const controller = scope.run(() => useAbortableRequest())!;

    const first = controller.start();
    expect(first.signal.aborted).toBe(false);
    expect(first.isCurrent()).toBe(true);
    expect(controller.active()).toBe(true);

    const second = controller.start();
    expect(first.signal.aborted).toBe(true);
    expect(first.isCurrent()).toBe(false);
    expect(second.signal.aborted).toBe(false);
    expect(second.isCurrent()).toBe(true);

    scope.stop();
    expect(second.signal.aborted).toBe(true);
    expect(second.isCurrent()).toBe(false);
    expect(controller.active()).toBe(false);
  });
});
