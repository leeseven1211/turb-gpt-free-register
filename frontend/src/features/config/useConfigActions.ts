import { onScopeDispose, watch } from 'vue';
import { useVisibilityGate } from '../../shared/useVisibilityGate';
import { createConfigActions, type ConfigActionDependencies } from './configActions';
import type { ConfigDraftOwner } from './contracts';

/** Component-scoped visibility lifecycle; accepted POSTs remain owned by Task Center. */
export function useConfigActions(owner: ConfigDraftOwner, dependencies: ConfigActionDependencies = {}) {
  const actions = createConfigActions(owner, dependencies);
  const foreground = useVisibilityGate(() => true);
  watch(
    foreground,
    (visible) => {
      actions.setForeground(visible);
    },
    { immediate: true, flush: 'sync' },
  );
  onScopeDispose(() => {
    actions.dispose();
  });
  return actions;
}
