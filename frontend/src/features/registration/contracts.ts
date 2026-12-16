import type {
  RegistrationActionResponse,
  RegistrationApi,
  RegistrationBatch,
  RegistrationBatchSummary,
  RegistrationCreateResponse,
  RegistrationId,
  RegistrationJob,
  RegistrationMeta,
  RegistrationSummary,
} from '../../api/registration';
export type RegistrationLoadOptions = { progress_batch_id?: string; automatic?: boolean; coalesce?: boolean };
export type RegistrationAction =
  | 'cancelAll'
  | 'stopBatch'
  | 'cancelBatch'
  | 'retryBatch'
  | 'stop'
  | 'delete'
  | 'retry'
  | 'deleteBulk'
  | 'retryBulk';
export interface RegistrationDeps {
  api?: RegistrationApi;
  visible?: boolean;
  notify?(message: string): void;
  confirm?(message: string): boolean | Promise<boolean>;
  openTask?(taskId: RegistrationId, runId?: RegistrationId | null, stepId?: string | null): void;
}
export interface RegistrationHandle {
  load(extra?: RegistrationLoadOptions): Promise<void>;
  ensureMeta(force?: boolean): Promise<void>;
  loadSources(): Promise<void>;
  setVisible(value: boolean): void;
  setBatch(id: string): Promise<void>;
  loadSummary(): Promise<void>;
  renderEmailSupply(value: RegistrationSummary['email_supply']): void;
  applySummary(value: RegistrationSummary): void;
  create(payload: {
    count: number;
    workers: number;
    email_source: string;
    debug_enabled: boolean;
  }): Promise<RegistrationCreateResponse>;
  action(path: string, payload?: unknown): Promise<RegistrationActionResponse>;
  runAction(
    kind: RegistrationAction,
    job?: RegistrationJob,
    ids?: RegistrationId[],
    debug?: boolean,
  ): Promise<RegistrationActionResponse | null>;
  openLog(id: RegistrationId, stepId?: string | null): void;
  closeDetail(): void;
  destroy(): void;
}
export interface RegistrationState {
  batch: RegistrationBatch | null;
  batches: RegistrationBatchSummary[];
  meta: RegistrationMeta | null;
  summary: RegistrationSummary | null;
  loading: boolean;
  error: string;
}
