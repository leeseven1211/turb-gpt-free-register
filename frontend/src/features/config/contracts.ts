import type { ComputedRef, DeepReadonly, Ref } from 'vue';
import type { NotifyFn } from '../../shared/toast';
import type {
  ConfigValue,
  ConfigUpdates,
  ConfigFieldErrors,
  ConfigRevision,
  ConfigField,
  WorkerApplication,
  ConfigApi,
} from '../../api/config/contracts';

// 保留原类型入口，页面及调用方逐步迁移。
export type {
  ConfigValue,
  ConfigUpdates,
  ConfigFieldErrors,
  ConfigRevision,
  ConfigOption,
  ConfigField,
  WorkerApplication,
  ConfigSaveResponse,
  ConfigApi,
} from '../../api/config/contracts';

export type SecretDraft = { mode: 'retain' } | { mode: 'set'; value: string | string[] } | { mode: 'clear' };

export interface ConfigCompositeDraft {
  mode: string;
  raw: string;
}

export interface ConfigSaveReceipt {
  savedKeys: string[];
  ignoredKeys: string[];
  persistedDbRevision: ConfigRevision;
  localSnapshotRevision: ConfigRevision;
  webReloaded: boolean | null;
  workerApplication: WorkerApplication;
  restartRequired: string[];
  refreshFailed: boolean;
}

export interface ConfigSaveOutcome {
  status: 'saved' | 'noop' | 'busy' | 'validation-error' | 'error' | 'disposed';
  receipt?: ConfigSaveReceipt;
  fields?: ConfigFieldErrors;
}

export interface ConfigSavedEvent {
  keys: readonly string[];
  receipt: ConfigSaveReceipt;
  /** Saved metadata only; secret contents are always empty. */
  fields: readonly ConfigField[];
}

export interface ConfigDraftDependencies {
  api: ConfigApi;
  initialFields?: ConfigField[];
  notify?: NotifyFn;
  onNavigateField?: (key: string) => void;
  validate?: (updates: ConfigUpdates, fields: readonly ConfigField[]) => ConfigFieldErrors;
}

export interface ConfigDraftOwner {
  readonly fields: Ref<readonly ConfigField[]>;
  readonly dirtyKeys: ComputedRef<string[]>;
  readonly dirtyCount: ComputedRef<number>;
  readonly fieldErrors: DeepReadonly<ConfigFieldErrors>;
  readonly loading: Ref<boolean>;
  readonly saving: Ref<boolean>;
  readonly error: Ref<string>;
  readonly refreshError: Ref<string>;
  readonly receipt: Ref<ConfigSaveReceipt | null>;
  readonly navigationTarget: Ref<{ key: string; generation: number } | null>;
  field(key: string): ConfigField | undefined;
  readField(key: string, source?: 'effective' | 'saved'): ConfigValue | undefined;
  isDirty(key: string): boolean;
  secretDraft(key: string): SecretDraft;
  readComposite(key: string): ConfigCompositeDraft | undefined;
  setField(key: string, value: ConfigValue, options?: { force?: boolean }): void;
  setSecret(key: string, draft: SecretDraft): void;
  clearSecret(key: string): void;
  setComposite(key: string, draft: ConfigCompositeDraft): void;
  reset(keys?: readonly string[]): void;
  initialize(): Promise<void>;
  refresh(options?: { force?: boolean }): Promise<void>;
  saveAll(options?: { notify?: NotifyFn | false }): Promise<ConfigSaveOutcome>;
  /** An explicit update map is the Roxy immediate-save command; no unrelated drafts are submitted. */
  saveSubset(keysOrUpdates: readonly string[] | ConfigUpdates): Promise<ConfigSaveOutcome>;
  navigateField(key: string): void;
  subscribeSaved(callback: (event: ConfigSavedEvent) => void): () => void;
  dispose(): void;
}
