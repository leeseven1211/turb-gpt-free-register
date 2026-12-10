import type { TaskId } from '../../api/taskIds';
import type { ProxyRecordView, ProxyRow, ProxyTrafficApi } from '../../api/proxy/contracts';

// 保留原类型入口，页面及调用方逐步迁移。
export type {
  ProxyRecordView,
  ProxyRow,
  ProxyQuery,
  ProxyPage,
  ProxySummary,
  ProxyPoolSnapshot,
  ProxyTrafficApi,
} from '../../api/proxy/contracts';

export type ProxyModuleView = 'pool' | 'records';

export interface ProxyTrafficDeps {
  api?: ProxyTrafficApi;
  visible?: boolean;
  view?: ProxyModuleView;
  facetLabel?(group: string, value: string): string;
  notify?(message: string): void;
  onReady?(): void;
  openTask?(taskId: TaskId, runId?: TaskId | null): void;
}
export interface ProxyTrafficHandle {
  load(view?: ProxyRecordView | null): Promise<void>;
  setVisible(value: boolean): void;
  setView(view: ProxyModuleView): void;
  closeDetail(options?: { restoreFocus?: boolean }): void;
  destroy(): void;
}
export interface ProxyDetailSnapshot {
  view: 'history' | 'traffic';
  row: ProxyRow;
  opener: HTMLElement | null;
}
