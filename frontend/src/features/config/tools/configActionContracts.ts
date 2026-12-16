import type { ComputedRef } from 'vue';
import type { TaskId } from '../../../api/taskIds';
import type { NotifyFn } from '../../../shared/toast';
import type { ConfigOption, ConfigSaveOutcome } from '../contracts';

export type ConfigActionName =
  | 'roxy'
  | 'proxy'
  | 'butler'
  | 'sentinel'
  | 'sub2api'
  | 'c2a'
  | 'concurrency'
  | 'concurrencyPreview'
  | 'sub2apiGroups'
  | 'liandongBrowserToken';
export type PollingAction = 'sentinel' | 'concurrency';
export interface ConfigActionReceipt {
  accepted: true;
  task_id: TaskId;
  run_id?: TaskId | null;
}
export interface ConfigActionState {
  loading: boolean;
  posting: boolean;
  text: string;
  error: string;
  snapshot: Record<string, unknown> | null;
  receipt: ConfigActionReceipt | null;
}
export interface RoxyWorkspace {
  id: string;
  projectId: string;
  label: string;
}
export interface ConfigActionDependencies {
  request?: (path: string, options?: RequestInit) => Promise<unknown>;
  onNavigateTasks?: (target: { registration?: boolean; types?: string[] }) => void;
  notify?: NotifyFn;
}
export interface ConfigActions {
  states: Record<ConfigActionName, ConfigActionState>;
  roxyWorkspaces: ComputedRef<RoxyWorkspace[]>;
  sub2apiGroups: ComputedRef<ConfigOption[]>;
  querySub2ApiGroups(): Promise<void>;
  loadRoxyWorkspaces(): Promise<void>;
  saveRoxySelection(workspaceId: string, projectId: string): Promise<ConfigSaveOutcome | undefined>;
  testProxy(): Promise<void>;
  testButler(): Promise<void>;
  getLiandongBrowserToken(): Promise<void>;
  refreshSentinel(options?: { silent?: boolean }): Promise<void>;
  checkSentinel(): Promise<void>;
  refreshSub2Api(): Promise<void>;
  checkSub2Api(): Promise<void>;
  refreshC2a(): Promise<void>;
  checkC2a(): Promise<void>;
  refreshConcurrency(options?: { details?: boolean; silent?: boolean }): Promise<void>;
  loadConcurrencyPreview(options?: { silent?: boolean }): Promise<void>;
  applyConcurrencyPreview(): string[];
  locateConcurrencyTasks(key: string): void;
  setVisible(action: PollingAction, visible: boolean): void;
  setForeground(visible: boolean): void;
  setPageActive(visible: boolean): void;
  dispose(): void;
}
