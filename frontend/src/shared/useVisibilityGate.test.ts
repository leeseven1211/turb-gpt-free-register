// @vitest-environment jsdom
import { afterEach, describe, expect, it } from 'vitest';
import { effectScope, nextTick, ref } from 'vue';
import { useVisibilityGate } from './useVisibilityGate';

let hiddenState = false;

function setHidden(hidden: boolean): void {
  hiddenState = hidden;
  Object.defineProperty(document, 'hidden', { configurable: true, get: () => hiddenState });
  document.dispatchEvent(new Event('visibilitychange'));
}

afterEach(() => {
  setHidden(false);
});

describe('useVisibilityGate', () => {
  it('combines host visibility and document.hidden and stops listening on dispose', async () => {
    setHidden(false);
    const hostVisible = ref(true);
    const scope = effectScope();
    const visible = scope.run(() => useVisibilityGate(() => hostVisible.value))!;

    expect(visible.value).toBe(true);

    hostVisible.value = false;
    await nextTick();
    expect(visible.value).toBe(false);

    hostVisible.value = true;
    await nextTick();
    expect(visible.value).toBe(true);

    setHidden(true);
    await nextTick();
    expect(visible.value).toBe(false);

    setHidden(false);
    await nextTick();
    expect(visible.value).toBe(true);

    scope.stop();
    setHidden(true);
    await nextTick();
    expect(visible.value).toBe(true);
  });
});
