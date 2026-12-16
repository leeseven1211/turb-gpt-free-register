import { request } from '../api/client';
import { accountQuery } from '../features/accounts/accountQuery';
import type { AccountListView } from '../features/accounts/queryAdapter';
import type { NotifyFn } from '../shared/toast';
import type { AccountsDomainHandle } from './domainContracts';
import type { ConsoleNavigation } from './navigation';
import type { ModuleWithViews } from './navigationTypes';

interface LookupAccountResponse {
  ok?: boolean;
  items?: Array<{
    id?: number | string;
    archived?: boolean;
    current_plan_type?: string | null;
    plan_type?: string | null;
    team_memberships?: Array<{ membership_state?: string | null }>;
  }>;
}

export function createAccountDetailNavigator(options: {
  nav: ConsoleNavigation;
  ensureAccounts: () => Promise<AccountsDomainHandle>;
  getAccountsHandle: () => AccountsDomainHandle | null;
  notify: NotifyFn;
}) {
  let generation = 0;

  function invalidate(): void {
    generation += 1;
  }

  function isCurrent(ticket: number, view: AccountListView): boolean {
    return (
      ticket === generation &&
      options.nav.activeTab.value === 'accounts' &&
      options.nav.moduleViews.accounts === view &&
      !document.hidden
    );
  }

  async function openDetailById(
    accountId: string | number,
    { trigger = null }: { trigger?: HTMLElement | null } = {},
  ): Promise<void> {
    const id = String(accountId ?? '').trim();
    if (!/^[1-9]\d*$/.test(id) || (typeof accountId === 'number' && !Number.isSafeInteger(accountId))) {
      options.notify('账号 ID 无效，无法打开详情');
      return;
    }
    let ticket = ++generation;
    try {
      const lookup = accountQuery.normalize({ team_scope: 'all', archived: 'all', q: `ID:${id}` });
      const params = accountQuery.toLegacy(lookup, { page: 1, page_size: 1 });
      params.set('include_facets', '0');
      const result = await request<LookupAccountResponse>(`/api/accounts?${params}`);
      if (ticket !== generation || document.hidden) return;
      if (result?.ok !== true || !Array.isArray(result.items)) {
        throw new Error('账号查询返回格式无效，请刷新后重试');
      }
      const row = result.items.find((item) => String(item.id) === id);
      if (!row) {
        options.notify(`未找到账号 #${id}，请刷新 Team 成员后重试`);
        return;
      }
      const joined =
        Array.isArray(row.team_memberships) &&
        row.team_memberships.some((item) => item?.membership_state === 'joined');
      const plan = (
        String(row.current_plan_type || '').trim() || String(row.plan_type || '').trim()
      ).toLowerCase();
      const targetView: AccountListView = row.archived
        ? 'archived'
        : plan.includes('plus') && !plan.includes('free')
          ? 'plus'
          : joined
            ? 'team'
            : 'active';

      options.getAccountsHandle()?.clearTeamCandidateMode();
      options.nav.setModuleView('accounts' as ModuleWithViews, targetView, true, 'none');
      options.nav.activateTab('accounts');
      ticket = ++generation;
      const handle = await options.ensureAccounts();
      if (!isCurrent(ticket, targetView)) return;
      const query = accountQuery.normalize({ ...accountQuery.viewScope(targetView), q: `ID:${id}` });
      handle.updateQuery(query);
      handle.setPage(1);
      await handle.refresh();
      if (!isCurrent(ticket, targetView)) return;
      const snapshot = accountQuery.normalize(handle.getActionContext().querySnapshot);
      if (JSON.stringify(snapshot) !== JSON.stringify(query)) return;
      if (!handle.getRowSnapshot(id)) {
        options.notify(`当前账号范围未找到账号 #${id}，请刷新 Team 成员后重试`);
        return;
      }
      handle.openDetail(id, trigger);
    } catch (error) {
      if (ticket === generation && !document.hidden) {
        const message = error instanceof Error ? error.message : String(error);
        options.notify(`账号详情打开失败：${message}`);
      }
    }
  }

  return { openDetailById, invalidate };
}
