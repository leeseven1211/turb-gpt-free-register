import type { OperationList, TaskFilters, tasksApi } from './tasks';

export interface TaskListReadQuery {
  filters: TaskFilters;
  page: number;
  pageSize: number;
}

export function readTaskListPage(
  api: Pick<typeof tasksApi, 'list'>,
  query: TaskListReadQuery,
  includeFacets: boolean,
  signal: AbortSignal,
): Promise<OperationList> {
  return api.list(
    {
      ...query.filters,
      page: query.page,
      page_size: query.pageSize,
      include_facets: includeFacets ? 1 : 0,
      include_batches: 0,
    },
    signal,
  );
}
