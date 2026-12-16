// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { effectScope, nextTick, ref } from 'vue';
import { useVisibilityPolling } from './useVisibilityPolling';

afterEach(() => {
  vi.useRealTimers();
  Object.defineProperty(document, 'hidden', { configurable: true, value: false });
});

describe('useVisibilityPolling', () => {
  it('pauses when hidden and avoids losing queued polls on quick toggle', async () => {
    vi.useFakeTimers();
    const visible = ref(true);
    let finishFirst!: () => void;
    const first = new Promise<void>((resolve) => {
      finishFirst = resolve;
    });
    const onPoll = vi
      .fn()
      .mockImplementationOnce(() => first)
      .mockResolvedValue(undefined);

    const scope = effectScope();
    scope.run(() =>
      useVisibilityPolling({
        visible: () => visible.value,
        shouldPoll: () => true,
        onPoll,
        intervalMs: 500,
      }),
    );

    await vi.advanceTimersByTimeAsync(500);
    expect(onPoll).toHaveBeenCalledTimes(1);

    visible.value = false;
    await nextTick();
    visible.value = true;
    await nextTick();

    finishFirst();
    await Promise.resolve();
    await Promise.resolve();
    expect(onPoll).toHaveBeenCalledTimes(2);

    await vi.advanceTimersByTimeAsync(500);
    expect(onPoll).toHaveBeenCalledTimes(3);

    scope.stop();
    await vi.advanceTimersByTimeAsync(1500);
    expect(onPoll).toHaveBeenCalledTimes(3);
  });

  it('supports dynamic intervalMs and onResume: false', async () => {
    vi.useFakeTimers();
    const visible = ref(true);
    const delay = ref(1000);
    const onPoll = vi.fn().mockResolvedValue(undefined);
    const scope = effectScope();
    scope.run(() =>
      useVisibilityPolling({
        visible: () => visible.value,
        onPoll,
        onResume: false,
        intervalMs: () => delay.value,
      }),
    );

    await vi.advanceTimersByTimeAsync(1000);
    expect(onPoll).toHaveBeenCalledTimes(1);

    delay.value = 2000;
    visible.value = false;
    await nextTick();
    visible.value = true;
    await nextTick();
    expect(onPoll).toHaveBeenCalledTimes(1);

    await vi.advanceTimersByTimeAsync(2000);
    expect(onPoll).toHaveBeenCalledTimes(2);
    scope.stop();
  });
});
