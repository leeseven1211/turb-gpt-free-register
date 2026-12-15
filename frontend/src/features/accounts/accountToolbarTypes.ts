import type { AccountActionContext } from './useAccounts';

export interface AccountToolbarState {
  selectedCount: number;
  archived: boolean;
  mixedArchive?: boolean;
  pending?: Readonly<Record<string, boolean>>;
  labels?: Readonly<Record<string, string>>;
}
export interface AccountToolbarCapability {
  enabled: boolean;
  reason?: string;
}
export type AccountToolbarCapabilities = Readonly<Record<string, AccountToolbarCapability | undefined>>;
export interface AccountToolbarButton {
  id: string;
  label: string;
  section: string;
  scope: 'batch' | 'global';
  action: string;
  className: string;
  title: string;
  selection: boolean;
  feature?: string;
}
export type AccountToolbarInvoke = (
  descriptor: string,
  context: AccountActionContext,
  trigger: HTMLElement,
) => unknown | Promise<unknown>;

export const ACCOUNT_TOOLBAR_SECTIONS = Object.freeze([
  '状态检测',
  '修复与补全',
  '密码与安全',
  '同步与流转',
  '复制与导出',
  '标记与高危',
]);
export const ACCOUNT_GLOBAL_TOOL_SECTIONS = Object.freeze(['批次创建', '全局清理']);
