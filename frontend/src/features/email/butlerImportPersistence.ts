import type { ButlerBatch, ButlerFilters, ButlerRequest, EmailStorage } from './contracts';

export const BUTLER_IMPORT_STORAGE_KEY = 'turb.butler-import.v1';

export interface RestoredButlerImport {
  request: ButlerRequest;
  filters?: ButlerFilters;
  batch?: ButlerBatch;
  resumePending?: string;
}

export function readPersistedButlerImport(storage: EmailStorage): RestoredButlerImport | null {
  const saved = JSON.parse(storage.getItem(BUTLER_IMPORT_STORAGE_KEY) || 'null');
  if (!saved || typeof saved.request_id !== 'string' || typeof saved.preview_token !== 'string') {
    return null;
  }
  const restored: RestoredButlerImport = {
    request: {
      request_id: saved.request_id,
      preview_token: saved.preview_token,
      filters: saved.filters,
    },
  };
  if (
    saved.filters &&
    typeof saved.filters.provider === 'string' &&
    Number.isSafeInteger(saved.filters.count)
  ) {
    restored.filters = { provider: saved.filters.provider, count: saved.filters.count };
  }
  if (typeof saved.batch_id === 'string' && saved.batch_id) {
    restored.batch = {
      batch_id: saved.batch_id,
      status: typeof saved.batch_status === 'string' ? saved.batch_status : 'running',
    };
    if (saved.batch_status !== 'cancelled' && typeof saved.resume_revision === 'string') {
      restored.resumePending = saved.resume_revision;
    }
  }
  return restored;
}

export function writePersistedButlerImport(
  storage: EmailStorage,
  state: { request: ButlerRequest | null; batch: ButlerBatch | null; resumePending: string | null },
): void {
  if (!state.request) return;
  storage.setItem(
    BUTLER_IMPORT_STORAGE_KEY,
    JSON.stringify({
      ...state.request,
      ...(state.batch ? { batch_id: state.batch.batch_id, batch_status: state.batch.status } : {}),
      ...(state.resumePending ? { resume_revision: state.resumePending } : {}),
    }),
  );
}

export function isPersistedBatchCancelled(storage: EmailStorage, batchId: string): boolean {
  try {
    const saved = JSON.parse(storage.getItem(BUTLER_IMPORT_STORAGE_KEY) || 'null');
    return saved?.batch_id === batchId && saved.batch_status === 'cancelled';
  } catch {
    return false;
  }
}
