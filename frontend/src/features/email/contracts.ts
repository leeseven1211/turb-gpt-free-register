import type { NotifyFn } from '../../shared/toast';
import type { LocalImportSource } from '../../api/email/contracts';

// 保留原类型入口，挂载、视图和存储依赖继续由领域层管理。
export type {
  LocalImportSource,
  EmailIdentity,
  EmailRow,
  InventoryFilters,
  InventoryQuery,
  InventoryPage,
  Facet,
  LocalImportPayload,
  LocalPreview,
  LocalImportResult,
  MutationItem,
  MutationResult,
  ButlerFilters,
  ButlerPreview,
  ButlerRequest,
  ButlerBatch,
  BatchResponse,
} from '../../api/email/contracts';

export type EmailView = 'list';

export interface EmailMountDependencies {
  view?: string;
  visible?: boolean;
  notify: NotifyFn;
  confirm?(message: string): boolean | Promise<boolean>;
  clipboard(text: string): Promise<void>;
  onInventoryChanged(): Promise<void>;
}

export interface EmailHandle {
  setView(view: string): void;
  setVisible(visible: boolean): void;
  refreshInventory(): Promise<void>;
  openImport(source?: LocalImportSource): Promise<void>;
  openButlerImport(): Promise<void>;
  closeDialogs(): void;
  destroy(): void;
}

export interface EmailStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}
