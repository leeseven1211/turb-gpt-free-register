import type { DomainKey } from './domainContracts';
import type { ConsoleTab, ModuleWithViews } from './navigationTypes';

export type SidebarIconName = ConsoleTab;

export interface SidebarSubnavItem {
  view: string;
  label: string;
}

export interface SidebarWorkspaceEntry {
  tab: ConsoleTab;
  label: string;
  meta?: string;
  moduleName?: Exclude<ModuleWithViews, 'outlook'>;
  subnavLabel?: string;
  subnavItems?: readonly SidebarSubnavItem[];
  isBulk?: boolean;
}

export const MODULE_SUBNAVS: Readonly<
  Record<Exclude<ModuleWithViews, 'outlook'>, readonly SidebarSubnavItem[]>
> = {
  register: [{ view: 'launch', label: '发起注册' }],
  accounts: [
    { view: 'active', label: '活跃账号' },
    { view: 'plus', label: 'Plus 账号' },
    { view: 'team', label: 'Team 账号' },
    { view: 'archived', label: '归档账号' },
    { view: 'sales', label: '贩卖区' },
  ],
  codex: [
    { view: 'active', label: '活跃账号' },
    { view: 'archived', label: '归档账号' },
  ],
  'proxy-traffic': [
    { view: 'pool', label: '代理池库存' },
    { view: 'records', label: '租约与流量' },
  ],
};

export const BULK_SUBNAVS: ReadonlyArray<{ view: 'list' | 'create'; label: string }> = [
  { view: 'list', label: '批次列表' },
  { view: 'create', label: '新建批次' },
];

export const WORKSPACE_MENU: readonly SidebarWorkspaceEntry[] = [
  { tab: 'overview', label: '总览' },
  {
    tab: 'register',
    label: '注册',
    meta: '实时',
    moduleName: 'register',
    subnavLabel: '注册中心子菜单',
    subnavItems: MODULE_SUBNAVS.register,
  },
  {
    tab: 'accounts',
    label: '账号',
    moduleName: 'accounts',
    subnavLabel: '账号资产子菜单',
    subnavItems: MODULE_SUBNAVS.accounts,
  },
  { tab: 'teams', label: 'Team 管理' },
  {
    tab: 'codex',
    label: 'Codex 授权',
    moduleName: 'codex',
    subnavLabel: 'Codex 授权子菜单',
    subnavItems: MODULE_SUBNAVS.codex,
  },
  {
    tab: 'bulk',
    label: '批量任务',
    subnavLabel: '批量任务子菜单',
    subnavItems: BULK_SUBNAVS,
    isBulk: true,
  },
  { tab: 'tasks', label: '任务中心', meta: '统一' },
  { tab: 'outlook', label: '邮箱池' },
  {
    tab: 'proxy-traffic',
    label: '代理与流量',
    moduleName: 'proxy-traffic',
    subnavLabel: '代理与流量子菜单',
    subnavItems: MODULE_SUBNAVS['proxy-traffic'],
  },
];

export const IDLE_PREFETCH_DOMAINS: readonly DomainKey[] = [
  'register',
  'accounts',
  'tasks',
  'email',
  'codex',
];

export function domainsForTab(tab: ConsoleTab, moduleView?: string): DomainKey[] {
  switch (tab) {
    case 'overview':
      return ['overview'];
    case 'register':
      return ['register'];
    case 'accounts':
      return moduleView === 'sales' ? ['sales'] : ['accounts'];
    case 'teams':
      return ['teams'];
    case 'codex':
      return ['codex'];
    case 'bulk':
      return ['bulk'];
    case 'tasks':
      return ['tasks'];
    case 'outlook':
      return ['email'];
    case 'proxy-traffic':
      return ['proxy'];
    case 'config':
      return ['config'];
  }
}
