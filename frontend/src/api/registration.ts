import { request as clientRequest } from './client';
import type { components } from './registration-schema';
import { parseTaskJson, type TaskId } from './taskIds';
import type { TaskDiagnostic } from './tasks';

const request = <T>(path: string, options: RequestInit = {}) =>
  clientRequest<T>(path, options, parseTaskJson);

export type RegistrationId = TaskId | string;
export type RegistrationSource = components['schemas']['RegistrationSource'];
export type RegistrationMeta = components['schemas']['RegistrationMeta'];
export type RegistrationSummary = components['schemas']['RegistrationSummary'];
export type RegistrationJob = components['schemas']['RegistrationJob'] & {
  diagnostic?: TaskDiagnostic | null;
};
export type RegistrationBatchSummary = components['schemas']['RegistrationBatchSummary'];
export type RegistrationBatch = RegistrationBatchSummary & {
  items: RegistrationJob[];
  workers?: number;
};
export interface JobsResponse {
  ok?: boolean;
  total?: number;
  status_counts?: Record<string, number>;
  progress_batch: RegistrationBatch | null;
  progress_batches?: RegistrationBatchSummary[];
}
export interface JobProgressResponse {
  ok: boolean;
  job?: RegistrationJob;
}
export type RegistrationCreatePayload = components['schemas']['CreateRegistrationRequest'];
export type RegistrationCreateResponse = components['schemas']['RegistrationCreateResponse'] & {
  jobs?: RegistrationJob[];
};
export type RegistrationActionResponse = components['schemas']['RegistrationActionResponse'] & {
  job?: RegistrationJob;
  jobs?: RegistrationJob[];
};
export type RegistrationLogResponse = components['schemas']['RegistrationLogResponse'] & {
  job?: RegistrationJob;
};
export type RegistrationDebugResponse = components['schemas']['RegistrationDebugResponse'];
export type RegistrationDiagnosticsResponse = components['schemas']['RegistrationDiagnosticsResponse'];
export type RegistrationCompareResponse = components['schemas']['RegistrationCompareResponse'];

export interface RegistrationApi {
  metadata(signal?: AbortSignal): Promise<RegistrationMeta>;
  summary(signal?: AbortSignal): Promise<RegistrationSummary>;
  jobs(params: { batchId: string; refreshGeneration: number }, signal?: AbortSignal): Promise<JobsResponse>;
  progress(id: RegistrationId, signal?: AbortSignal): Promise<JobProgressResponse>;
  create(
    payload: { count: number; workers: number; email_source: string; debug_enabled: boolean },
    signal?: AbortSignal,
  ): Promise<RegistrationCreateResponse>;
  action(path: string, payload?: unknown, signal?: AbortSignal): Promise<RegistrationActionResponse>;
  log(id: RegistrationId, signal?: AbortSignal): Promise<RegistrationLogResponse>;
  debug(id: RegistrationId, signal?: AbortSignal): Promise<RegistrationDebugResponse>;
  diagnostics(id: RegistrationId, signal?: AbortSignal): Promise<RegistrationDiagnosticsResponse>;
  compare(id: RegistrationId, signal?: AbortSignal): Promise<RegistrationCompareResponse>;
}
const json = (payload: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(payload ?? {}),
});
export function createRegistrationApi(): RegistrationApi {
  return {
    metadata: (signal) => request<RegistrationMeta>('/api/email-sources', { signal }),
    summary: (signal) => request<RegistrationSummary>('/api/summary', { signal }),
    jobs: ({ batchId, refreshGeneration }, signal) => {
      // 批次只取摘要，展开任务时再读取单条进度。
      const params = new URLSearchParams({
        view: 'batch',
        progress_batch_id: batchId,
        refresh_generation: String(refreshGeneration),
        progress_detail: '0',
      });
      return request<JobsResponse>(`/api/jobs?${params}`, { signal });
    },
    progress: (id, signal) =>
      request<JobProgressResponse>(`/api/jobs/${encodeURIComponent(String(id))}/progress`, { signal }),
    create: (payload, signal) =>
      request<RegistrationCreateResponse>('/api/jobs', { ...json(payload), signal }),
    action: (path, payload = {}, signal) =>
      request<RegistrationActionResponse>(path, { ...json(payload), signal }),
    log: (id, signal) =>
      request<RegistrationLogResponse>(`/api/jobs/${encodeURIComponent(String(id))}/log`, { signal }),
    debug: (id, signal) =>
      request<RegistrationDebugResponse>(`/api/jobs/${encodeURIComponent(String(id))}/debug?limit=300`, {
        signal,
      }),
    diagnostics: (id, signal) =>
      request<RegistrationDiagnosticsResponse>(
        `/api/jobs/${encodeURIComponent(String(id))}/diagnostics?limit=100`,
        {
          signal,
        },
      ),
    compare: (id, signal) =>
      request<RegistrationCompareResponse>(`/api/jobs/${encodeURIComponent(String(id))}/debug/compare`, {
        signal,
      }),
  };
}
