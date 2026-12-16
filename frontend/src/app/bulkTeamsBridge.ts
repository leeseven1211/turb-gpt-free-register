import type { AccountSelectionSnapshot } from '../features/accounts/useAccounts';
import type { BulkNavigation } from '../features/bulk/contracts';
import type { AccountsJoinRequestPayload, TeamsNavigationState } from '../features/teams/contracts';
import type { NotifyFn } from '../shared/toast';
import type { DomainHandleMap, DomainKey } from './domainContracts';
import type { ConsoleNavigation } from './navigation';
import type { ModuleWithViews } from './navigationTypes';

const TEAM_ID_RE = /^[1-9]\d*$/;
const BULK_KEYS = [
  'batch_id',
  'round_id',
  'result_state',
  'cursor',
  'q',
  'operation',
  'state',
  'created_from',
  'created_to',
] as const;

export function normalizeBulkNav(raw: Record<string, unknown> = {}): BulkNavigation {
  const view = raw.view === 'create' || raw.view === 'detail' ? raw.view : 'list';
  const nav: Record<string, unknown> = { tab: 'bulk', view };
  for (const key of BULK_KEYS) {
    if (typeof raw[key] === 'string' && raw[key]) nav[key] = raw[key];
  }
  if (view === 'detail') {
    if (!TEAM_ID_RE.test(String(nav.batch_id || ''))) return { tab: 'bulk', view: 'list' };
    if (nav.q || raw.reason_code) {
      delete nav.q;
      delete nav.cursor;
    }
    if (
      ['attention_required', 'request_unknown', 'manual_reconcile', 'unknown', 'unconfirmed'].includes(
        String(nav.result_state || ''),
      )
    ) {
      nav.result_state = 'failed';
    }
  }
  return nav as unknown as BulkNavigation;
}

export function createBulkTeamsBridge(options: {
  nav: ConsoleNavigation;
  doc: Document;
  notify: NotifyFn;
  handles: Partial<DomainHandleMap>;
  ensureDomain: <K extends DomainKey>(domain: K) => Promise<DomainHandleMap[K]>;
  invalidateAccountDetail: () => void;
}) {
  let bulkGeneration = 0;
  let bulkNav: BulkNavigation = { tab: 'bulk', view: 'list' };
  let pendingBulkAccounts: {
    selected: boolean;
    operationKey: string;
    snapshot: AccountSelectionSnapshot;
    generation: number;
  } | null = null;
  let drainingBulkAccounts: Promise<void> | null = null;

  let teamsGeneration = 0;
  let teamsNav: TeamsNavigationState = { tab: 'teams', view: 'list' };
  let pendingTeamsJoin: { payload: AccountsJoinRequestPayload; generation: number } | null = null;
  let drainingTeamsJoin: Promise<void> | null = null;
  let pendingTeamCandidate: { team_id: string; effective_name: string } | null = null;

  async function drainBulk(api: DomainHandleMap['bulk']): Promise<void> {
    if (drainingBulkAccounts) return drainingBulkAccounts;
    const req = pendingBulkAccounts;
    if (
      !req ||
      req.generation !== bulkGeneration ||
      options.nav.activeTab.value !== 'bulk' ||
      options.doc.hidden
    ) {
      return;
    }
    const run = Promise.resolve()
      .then(() => {
        if (req !== pendingBulkAccounts || req.generation !== bulkGeneration) return;
        return api.fromAccounts(req.selected, req.operationKey, req.snapshot);
      })
      .then(() => {
        if (pendingBulkAccounts === req) pendingBulkAccounts = null;
      });
    drainingBulkAccounts = run;
    try {
      await run;
    } finally {
      if (drainingBulkAccounts === run) drainingBulkAccounts = null;
    }
  }

  async function drainTeams(api: DomainHandleMap['teams']): Promise<void> {
    if (drainingTeamsJoin) {
      await drainingTeamsJoin;
      return drainTeams(api);
    }
    const req = pendingTeamsJoin;
    if (
      !req ||
      req.generation !== teamsGeneration ||
      options.nav.activeTab.value !== 'teams' ||
      options.doc.hidden
    ) {
      return;
    }
    const run = Promise.resolve().then(async () => {
      if (req !== pendingTeamsJoin || req.generation !== teamsGeneration || options.doc.hidden) return;
      await api.openJoinFromAccounts(req.payload);
      if (pendingTeamsJoin === req) pendingTeamsJoin = null;
    });
    drainingTeamsJoin = run;
    try {
      await run;
    } finally {
      if (drainingTeamsJoin === run) drainingTeamsJoin = null;
    }
  }

  function restoreBulkState(raw: Record<string, unknown>): void {
    bulkGeneration += 1;
    pendingBulkAccounts = null;
    bulkNav = normalizeBulkNav(raw);
    options.handles.bulk?.restoreNavigation(bulkNav);
  }

  async function openBulkNavigation(
    view: 'list' | 'create' | 'detail',
    extra: Record<string, unknown> = {},
  ): Promise<void> {
    restoreBulkState({ tab: 'bulk', view, ...extra });
    const ticket = bulkGeneration;
    options.nav.activateTab('bulk', true, 'none');
    options.nav.recordNavigationHistory('push');
    try {
      const api = await options.ensureDomain('bulk');
      if (ticket !== bulkGeneration || options.nav.activeTab.value !== 'bulk') return;
      await api.activate();
    } catch (error) {
      options.notify(`批量任务加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  async function openBulkFromAccounts(
    selected = false,
    payload?: { ids: readonly string[]; query: Record<string, unknown> },
  ): Promise<void> {
    const snapshot = payload
      ? (options.handles.accounts?.getAccountSelectionSnapshot() ??
        (payload as unknown as AccountSelectionSnapshot))
      : options.handles.accounts?.getAccountSelectionSnapshot();
    if (!snapshot) {
      options.notify('账号范围未就绪，请返回账号页重试');
      return;
    }
    if (selected && !snapshot.ids?.length) {
      options.notify('请先选择账号');
      return;
    }
    bulkGeneration += 1;
    pendingBulkAccounts = {
      selected,
      operationKey: 'plan_check',
      snapshot: JSON.parse(JSON.stringify(snapshot)) as AccountSelectionSnapshot,
      generation: bulkGeneration,
    };
    bulkNav = { tab: 'bulk', view: 'create' };
    options.nav.activateTab('bulk', true, 'none');
    try {
      const api = await options.ensureDomain('bulk');
      await drainBulk(api);
    } catch (error) {
      options.notify(`批量任务加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  function restoreTeamsState(raw: Record<string, unknown>): void {
    teamsGeneration += 1;
    pendingTeamsJoin = null;
    teamsNav =
      raw.view === 'detail' && typeof raw.team_id === 'string' && TEAM_ID_RE.test(raw.team_id.trim())
        ? {
            tab: 'teams',
            view: 'detail',
            team_id: raw.team_id.trim(),
            section: raw.section === 'invitations' ? 'invitations' : 'members',
          }
        : { tab: 'teams', view: 'list' };
    options.handles.teams?.navigate(teamsNav, 'replace', { emit: false });
  }

  async function navigateTeams(
    raw: Record<string, unknown>,
    mode: 'push' | 'replace' = 'push',
  ): Promise<void> {
    restoreTeamsState(raw);
    const ticket = teamsGeneration;
    options.nav.activateTab('teams', true, 'none');
    options.nav.recordNavigationHistory(mode);
    try {
      const api = await options.ensureDomain('teams');
      if (ticket !== teamsGeneration || options.nav.activeTab.value !== 'teams') return;
      api.navigate(teamsNav, mode, { emit: false });
      api.setVisible(!options.doc.hidden);
    } catch (error) {
      options.notify(`Team 管理加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  async function openJoinFromAccounts(payload: Record<string, unknown>): Promise<void> {
    const targetTeamId =
      typeof payload.targetTeamId === 'string' && TEAM_ID_RE.test(payload.targetTeamId.trim())
        ? payload.targetTeamId.trim()
        : null;
    teamsGeneration += 1;
    pendingTeamsJoin = {
      payload: JSON.parse(JSON.stringify({ ...payload, targetTeamId })) as AccountsJoinRequestPayload,
      generation: teamsGeneration,
    };
    if (targetTeamId) {
      teamsNav = { tab: 'teams', view: 'detail', team_id: targetTeamId, section: 'invitations' };
      options.handles.teams?.navigate(teamsNav, 'replace', { emit: false });
    }
    options.nav.activateTab('teams', true, 'push');
    try {
      const api = await options.ensureDomain('teams');
      api.setVisible(options.nav.activeTab.value === 'teams' && !options.doc.hidden);
      await drainTeams(api);
    } catch (error) {
      options.notify(`Team 管理加载失败：${error instanceof Error ? error.message : String(error)}`);
    }
  }

  function enterTeamCandidateMode(team: { team_id: string; effective_name?: string }): void {
    if (!team?.team_id) return;
    options.invalidateAccountDetail();
    const normalized = { team_id: String(team.team_id), effective_name: String(team.effective_name || '') };
    options.nav.setModuleView('accounts' as ModuleWithViews, 'active', true, 'none');
    if (options.handles.accounts) {
      pendingTeamCandidate = null;
      options.handles.accounts.enterTeamCandidateMode(normalized);
    } else {
      pendingTeamCandidate = normalized;
    }
    options.nav.activateTab('accounts');
  }

  function consumeTeamCandidate() {
    const team = pendingTeamCandidate;
    pendingTeamCandidate = null;
    return team;
  }

  return {
    drainBulk,
    drainTeams,
    getBulkState: () => ({ ...(options.handles.bulk?.navigationState() ?? bulkNav), tab: 'bulk' }),
    getBulkNav: () => bulkNav,
    restoreBulkState,
    openBulkNavigation,
    openBulkFromAccounts,
    getTeamsState: () => ({ ...(options.handles.teams?.navigationState() ?? teamsNav), tab: 'teams' }),
    getTeamsNav: () => teamsNav,
    restoreTeamsState,
    navigateTeams,
    openJoinFromAccounts,
    enterTeamCandidateMode,
    consumeTeamCandidate,
  };
}
