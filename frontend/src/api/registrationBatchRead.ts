import type { JobsResponse, RegistrationApi } from './registration';

interface RegistrationBatchReadQuery {
  listQuery: Record<string, string | number>;
  batchId: string;
  refreshGeneration: number;
}

export function readRegistrationBatchPage(
  api: Pick<RegistrationApi, 'jobs'>,
  query: RegistrationBatchReadQuery,
  signal: AbortSignal,
): Promise<JobsResponse> {
  // 批次列表使用轻量投影，展开任务时再读取单条进度。
  return api.jobs({
    paged: 1,
    ...query.listQuery,
    view: 'batch',
    progress_batch_id: query.batchId,
    refresh_generation: query.refreshGeneration,
    progress_detail: 0,
  }, signal);
}
