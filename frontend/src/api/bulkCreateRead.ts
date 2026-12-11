import type { BulkId } from './bulk';

export function bulkQueryFacetsPath(queryJson: string): string {
  return `/query-facets?query=${encodeURIComponent(queryJson)}`;
}

export function bulkSelectionStatusPath(selectionId: BulkId): string {
  return `/selections/${encodeURIComponent(selectionId)}?page_size=1`;
}
