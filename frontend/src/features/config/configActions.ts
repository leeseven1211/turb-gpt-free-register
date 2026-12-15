import { computed } from 'vue';
import type { ConfigDraftOwner, ConfigOption } from './contracts';
import type { ConfigActionDependencies, ConfigActions, RoxyWorkspace } from './tools/configActionContracts';
import { createConfigActionRuntime } from './tools/useConfigActionState';
import { createConfigConnectionActions } from './tools/configConnectionActions';
import { createConfigInspectionActions } from './tools/configInspectionActions';
import { createConfigConcurrencyActions } from './tools/configConcurrencyActions';

export type {
  ConfigActionName,
  PollingAction,
  ConfigActionReceipt,
  ConfigActionState,
  RoxyWorkspace,
  ConfigActionDependencies,
  ConfigActions,
} from './tools/configActionContracts';

/** 保留公开动作门面，状态、网络和各领域动作分别维护。 */
export function createConfigActions(
  owner: ConfigDraftOwner,
  dependencies: ConfigActionDependencies = {},
): ConfigActions {
  const runtime = createConfigActionRuntime(owner, dependencies, {
    refreshSentinel: (options): Promise<void> => inspection.refreshSentinel(options),
    refreshConcurrency: (options): Promise<void> => concurrency.refreshConcurrency(options),
  });
  const { states, setVisible, setForeground, setPageActive, dispose } = runtime;
  const { loadRoxyWorkspaces, saveRoxySelection, testProxy, testButler, getLiandongBrowserToken } =
    createConfigConnectionActions(owner, runtime);
  const inspection = createConfigInspectionActions(runtime);
  const {
    querySub2ApiGroups,
    refreshSentinel,
    checkSentinel,
    refreshSub2Api,
    checkSub2Api,
    refreshC2a,
    checkC2a,
  } = inspection;
  const concurrency = createConfigConcurrencyActions(owner, dependencies, runtime);
  const { refreshConcurrency, loadConcurrencyPreview, applyConcurrencyPreview, locateConcurrencyTasks } =
    concurrency;
  return {
    states,
    sub2apiGroups: computed(() => (states.sub2apiGroups.snapshot?.options || []) as ConfigOption[]),
    querySub2ApiGroups,
    roxyWorkspaces: computed(() => (states.roxy.snapshot?.items || []) as RoxyWorkspace[]),
    loadRoxyWorkspaces,
    saveRoxySelection,
    testProxy,
    testButler,
    getLiandongBrowserToken,
    refreshSentinel,
    checkSentinel,
    refreshSub2Api,
    checkSub2Api,
    refreshC2a,
    checkC2a,
    refreshConcurrency,
    loadConcurrencyPreview,
    applyConcurrencyPreview,
    locateConcurrencyTasks,
    setVisible,
    setForeground,
    setPageActive,
    dispose,
  };
}
