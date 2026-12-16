import type { BulkNavigation } from '../features/bulk/contracts';
import type { TeamsNavigationState } from '../features/teams/contracts';

export const NAV_HISTORY_KEY = 'gptConsoleNav';

export const NAV_ALLOWED_TABS = [
  'overview',
  'register',
  'bulk',
  'teams',
  'tasks',
  'accounts',
  'codex',
  'outlook',
  'proxy-traffic',
  'config',
] as const;

export type ConsoleTab = (typeof NAV_ALLOWED_TABS)[number];
export type ModuleWithViews = 'register' | 'accounts' | 'codex' | 'outlook' | 'proxy-traffic';

export type BulkNavSnapshot = BulkNavigation;
export interface TeamsNavSnapshot extends TeamsNavigationState {
  tab: 'teams';
}

export interface ConsoleNavigationState {
  tab: ConsoleTab;
  module?: ModuleWithViews;
  view?: string;
  team_id?: string;
  section?: 'members' | 'invitations';
  batch_id?: string | number;
  round_id?: string | number;
  result_state?: string;
  reason_code?: string;
  cursor?: string;
  q?: string;
  operation?: string;
  state?: string;
  created_from?: string;
  created_to?: string;
}

export const TAB_META: Readonly<Record<ConsoleTab, { title: string; description: string }>> = {
  overview: { title: '平台总览', description: '账号、邮箱、任务和网络资源运行状态' },
  register: { title: '注册中心', description: '发起批次并追踪自动化注册流程' },
  bulk: { title: '批量任务', description: '按筛选范围创建、暂停和追踪批量账号操作' },
  teams: { title: 'Team 管理', description: '管理工作区成员、批量拉人与席位边界' },
  tasks: { title: '任务中心', description: '统一查看注册、恢复、Codex 补跑和账号操作的任务链路' },
  accounts: { title: '账号资产', description: '查询、筛选和批量维护已注册账号' },
  codex: { title: 'Codex 授权', description: '管理 OAuth 凭证、归档与导出状态' },
  outlook: { title: '邮箱资源池', description: '统一维护注册邮箱素材及可用状态' },
  'proxy-traffic': { title: '代理与流量', description: '查看持久化线路租约、线路历史和请求流量' },
  config: { title: '运行配置', description: '调整安全的运行参数与服务集成' },
};

export const MODULE_VIEW_META: Readonly<Record<ModuleWithViews, Readonly<Record<string, string>>>> = {
  register: { launch: '配置邮箱来源、批次数量与并发线程' },
  accounts: {
    active: '查询、筛选和批量维护活跃账号',
    plus: '查看当前套餐为 Plus 的未归档账号',
    team: '查看已归属本地 Team 工作区的未归档账号及其角色',
    archived: '集中查看和恢复已归档账号',
    sales: '管理待售账号、店铺库存与销售记录',
  },
  codex: {
    active: '查询、导出和批量维护未归档的 Codex 授权凭证',
    archived: '集中查看和恢复已归档的 Codex 授权凭证',
  },
  outlook: { list: '查询、导入和批量维护邮箱资源' },
  'proxy-traffic': {
    pool: '查看独立代理池库存、容量和线路状态',
    records: '查看当前租约、线路历史和请求流量',
  },
};

const BULK_QUERY_KEYS = [
  'batch_id',
  'round_id',
  'result_state',
  'reason_code',
  'cursor',
  'q',
  'operation',
  'state',
  'created_from',
  'created_to',
] as const;

export function navigationModuleForTab(tab: string | null | undefined): ModuleWithViews | null {
  return tab === 'register' ||
    tab === 'accounts' ||
    tab === 'codex' ||
    tab === 'outlook' ||
    tab === 'proxy-traffic'
    ? tab
    : null;
}

export function normalizeNavigationState(
  raw: Record<string, unknown> | null | undefined,
): ConsoleNavigationState {
  const rawTab = typeof raw?.tab === 'string' ? raw.tab : '';
  const tab: ConsoleTab = NAV_ALLOWED_TABS.includes(rawTab as ConsoleTab)
    ? (rawTab as ConsoleTab)
    : 'overview';
  if (tab === 'bulk') {
    const view = raw?.view === 'create' || raw?.view === 'detail' ? raw.view : 'list';
    const nav: ConsoleNavigationState = { tab, view };
    for (const key of BULK_QUERY_KEYS) {
      const value = raw?.[key];
      if (value) nav[key] = String(value);
    }
    if (nav.view === 'detail' && !/^\d+$/.test(String(nav.batch_id || ''))) return { tab, view: 'list' };
    return nav;
  }
  if (tab === 'teams') {
    if (raw?.view === 'detail') {
      const teamId = typeof raw.team_id === 'string' ? raw.team_id.trim() : '';
      if (!/^[1-9]\d*$/.test(teamId)) return { tab, view: 'list' };
      const section = raw.section === 'invitations' ? 'invitations' : 'members';
      return { tab, view: 'detail', team_id: teamId, section };
    }
    return { tab, view: 'list' };
  }
  const moduleName = navigationModuleForTab(tab);
  const view = moduleName === 'outlook' ? 'list' : typeof raw?.view === 'string' ? raw.view : '';
  if (moduleName && view && MODULE_VIEW_META[moduleName][view] !== undefined) {
    return { tab, module: moduleName, view };
  }
  return { tab };
}

export function navigationHash(state: ConsoleNavigationState | Record<string, unknown>): string {
  const nav = normalizeNavigationState(state as Record<string, unknown>);
  if (nav.tab === 'bulk') {
    const params: Record<string, string> = {};
    for (const key of BULK_QUERY_KEYS) {
      const val = nav[key];
      if (val != null && val !== '') params[key] = String(val);
    }
    const query = new URLSearchParams(params).toString();
    return `#bulk/${nav.view || 'list'}${query ? `?${query}` : ''}`;
  }
  if (nav.tab === 'teams') {
    if (nav.view === 'detail' && nav.team_id) {
      const query = new URLSearchParams({
        team_id: nav.team_id,
        section: nav.section || 'members',
      }).toString();
      return `#teams/detail?${query}`;
    }
    return '#teams';
  }
  return `#${nav.tab}${nav.module && nav.view ? `/${encodeURIComponent(nav.view)}` : ''}`;
}

export function parseNavigationHash(hash: string | null | undefined): ConsoleNavigationState | null {
  const raw = String(hash || '');
  const bulk = raw.match(/^#bulk(?:\/(list|create|detail))?(?:\?(.*))?$/);
  if (bulk) {
    return normalizeNavigationState({
      ...Object.fromEntries(new URLSearchParams(bulk[2] || '')),
      tab: 'bulk',
      view: bulk[1] || 'list',
    });
  }
  const teams = raw.match(/^#teams(?:\/(list|detail))?(?:\?(.*))?$/);
  if (teams) {
    return normalizeNavigationState({
      ...Object.fromEntries(new URLSearchParams(teams[2] || '')),
      tab: 'teams',
      view: teams[1] || 'list',
    });
  }
  const parts = raw.replace(/^#/, '').split('/').filter(Boolean);
  if (!parts.length || !NAV_ALLOWED_TABS.includes(parts[0] as ConsoleTab) || parts.length > 2) return null;
  let view = '';
  if (parts[1]) {
    try {
      view = decodeURIComponent(parts[1]);
    } catch {
      return null;
    }
  }
  const nav = normalizeNavigationState({ tab: parts[0], view });
  return parts[1] && !nav.view ? null : nav;
}
