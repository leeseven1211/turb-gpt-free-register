import { computed, onScopeDispose, ref, type ComputedRef } from 'vue';

/**
 * 结合组件自身可见状态与浏览器标签页可见性 (`document.hidden`)。
 * 宿主停用或标签页切至后台时返回 false，并在作用域销毁时移除事件监听。
 */
export function useVisibilityGate(hostVisible: () => boolean): ComputedRef<boolean> {
  const browser = typeof document === 'undefined' ? null : document;
  const browserVisible = ref(!browser?.hidden);
  const update = () => {
    browserVisible.value = !browser?.hidden;
  };

  browser?.addEventListener('visibilitychange', update);
  onScopeDispose(() => browser?.removeEventListener('visibilitychange', update));

  return computed(() => hostVisible() && browserVisible.value);
}
