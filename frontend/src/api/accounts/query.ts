import type { components } from '../accounts-schema';

export type AccountQuerySpec = components['schemas']['AccountQuerySpec'];

/** 账号读取 API 只依赖查询序列化，视图与查询编辑由领域管理。 */
export interface AccountQuerySerializer {
  toLegacy(raw: AccountQuerySpec, paging?: Record<string, string | number>): URLSearchParams;
}

export function accountQuerySignature(
  serializer: AccountQuerySerializer,
  query: AccountQuerySpec,
  pagination?: { page: number; pageSize: number },
): string {
  if (!pagination) return serializer.toLegacy(query).toString();
  return serializer
    .toLegacy(query, {
      page: pagination.page,
      page_size: pagination.pageSize,
    })
    .toString();
}
