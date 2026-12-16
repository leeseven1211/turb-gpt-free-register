import { request } from './client';
import { parseTaskJson } from './taskIds';
import {
  parseBulkMutationJson,
  projectBulkMutation,
  submitBulkMutation,
  type BulkMutationOptions,
} from './bulkMutations';
import type {
  BatchResponse,
  ButlerFilters,
  ButlerPreview,
  ButlerRequest,
  EmailIdentity,
  InventoryPage,
  InventoryQuery,
  InventoryResponse,
  LocalImportPayload,
  LocalImportResult,
  LocalPreview,
  MutationResult,
} from './email/contracts';
export type EmailRequest = (path: string, options?: RequestInit) => Promise<unknown>;
export function createEmailApi(
  send: EmailRequest = (path, options) =>
    request(
      path,
      options,
      path.startsWith('/api/bulk-mutations/') ||
        path === '/api/outlook/status-bulk' ||
        path === '/api/outlook/delete-bulk'
        ? parseBulkMutationJson
        : parseTaskJson,
    ),
) {
  const get = <T>(path: string, signal?: AbortSignal) => send(path, { signal }) as Promise<T>;
  const post = <T>(path: string, body: unknown, signal?: AbortSignal) =>
    send(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      ...(signal ? { signal } : {}),
    }) as Promise<T>;
  return {
    async inventory(
      { page, pageSize, filters }: InventoryQuery,
      signal?: AbortSignal,
    ): Promise<InventoryPage> {
      const { source, q, status, usedDate, usage } = filters;
      const params = new URLSearchParams({
        paged: '1',
        page: String(page),
        page_size: String(pageSize),
        source,
        q,
        status,
        used_date: usedDate,
        usage: String(usage || ''),
      });
      const result = await get<InventoryResponse>(`/api/outlook?${params}`, signal);
      return {
        items: result.items || [],
        total: Math.max(0, Number(result.total) || 0),
        facets: result.facets || {},
      };
    },
    secret: (item: EmailIdentity, signal?: AbortSignal) =>
      get<{ value?: string }>(
        `/api/outlook/secret?${new URLSearchParams({ ...item, field: 'copy_line' })}`,
        signal,
      ),
    secrets: (items: EmailIdentity[], signal?: AbortSignal) =>
      post<{ values?: { value?: string }[]; skipped?: MutationResult['skipped'] }>(
        '/api/outlook/secret-bulk',
        { items, field: 'copy_line' },
        signal,
      ),
    status: (body: EmailIdentity & { status: string; note: string }) =>
      post<MutationResult>('/api/outlook/status', body),
    bulkStatus: async (
      body: { items: EmailIdentity[]; status: string; source: string; note: string },
      options?: BulkMutationOptions,
    ) =>
      projectBulkMutation(
        await submitBulkMutation(send, '/api/outlook/status-bulk', body, options),
        'email',
        'update',
      ) as MutationResult,
    delete: (item: EmailIdentity) => post<MutationResult>('/api/outlook/delete', item),
    bulkDelete: async (body: { items: EmailIdentity[]; source: string }, options?: BulkMutationOptions) =>
      projectBulkMutation(
        await submitBulkMutation(send, '/api/outlook/delete-bulk', body, options),
        'email',
        'delete',
      ) as MutationResult,
    localPreview: (body: LocalImportPayload, signal?: AbortSignal) =>
      post<LocalPreview>('/api/outlook/import-preview', body, signal),
    localImport: (body: LocalImportPayload) => post<LocalImportResult>('/api/outlook/import', body),
    options: (signal?: AbortSignal) =>
      get<{ providers?: { value: string; label: string }[] }>('/api/email-butler/import-options', signal),
    butlerPreview: (body: ButlerFilters, signal?: AbortSignal) =>
      post<ButlerPreview>('/api/email-butler/import-preview', body, signal),
    createBatch: (body: Pick<ButlerRequest, 'request_id' | 'preview_token'>) =>
      post<BatchResponse>('/api/email-butler/imports', body),
    batch: (id: string, signal?: AbortSignal) =>
      get<BatchResponse>(`/api/email-butler/imports/${encodeURIComponent(id)}`, signal),
    retryBatch: (id: string, body: Pick<ButlerRequest, 'request_id' | 'preview_token'>) =>
      post<BatchResponse>(`/api/email-butler/imports/${encodeURIComponent(id)}/retry`, body),
    cancelBatch: (id: string) =>
      send(`/api/email-butler/imports/${encodeURIComponent(id)}/cancel`, {
        method: 'POST',
      }) as Promise<BatchResponse>,
  };
}
export type EmailApi = ReturnType<typeof createEmailApi>;
