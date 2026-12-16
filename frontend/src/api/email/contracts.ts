import type { components } from '../email-schema';

/** 邮箱库存、导入和批次的 HTTP 传输契约。 */

export type LocalImportSource = components['schemas']['LocalImportSource'];
export type EmailIdentity = components['schemas']['EmailIdentity'];
export type EmailRow = components['schemas']['EmailRow'];

export interface InventoryFilters {
  source: string;
  q: string;
  status: string;
  usedDate: string;
  usage: string;
}

export interface InventoryQuery {
  page: number;
  pageSize: number;
  filters: InventoryFilters;
}

export type Facet = components['schemas']['Facet'];
export type InventoryResponse = components['schemas']['InventoryResponse'];

export interface InventoryPage {
  items: EmailRow[];
  total: number;
  facets: NonNullable<InventoryResponse['facets']>;
}

export type LocalImportPayload = components['schemas']['LocalImportPayload'];
export type LocalPreview = components['schemas']['LocalPreview'];
export type LocalImportResult = components['schemas']['LocalImportResult'];
export type MutationItem = components['schemas']['MutationItem'];
export type MutationResult = components['schemas']['MutationResult'];
export type ButlerFilters = components['schemas']['ButlerFilters'];
export type ButlerPreview = components['schemas']['ButlerPreview'];
export type ButlerRequest = components['schemas']['ButlerRequest'];
export type ButlerBatch = components['schemas']['ButlerBatch'];
export type BatchResponse = components['schemas']['BatchResponse'];
