import { computed, onScopeDispose, ref } from 'vue';

export function useTeamVisibility(hostVisible: () => boolean) {
  const browser = typeof document === 'undefined' ? null : document;
  const browserVisible = ref(!browser?.hidden);
  const update = () => { browserVisible.value = !browser?.hidden; };

  browser?.addEventListener('visibilitychange', update);
  onScopeDispose(() => browser?.removeEventListener('visibilitychange', update));

  return computed(() => hostVisible() && browserVisible.value);
}
