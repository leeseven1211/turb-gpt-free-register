import { optionalTeamDecimalId } from './teams/ids';
import { parseTeamJson } from './teams/json';
import type { TeamDTO, TeamDecimalId } from './teams/contracts';
import type { components } from './teams-schema';

type Schemas = components['schemas'];

/** 普通账号接口的已确认成员关系摘要，不附加未确认邀请事实。 */
export type AccountTeamMembershipBadge = Pick<TeamDTO, 'workspace_id' | 'name' | 'display_name' | 'role'> & {
  team_id: TeamDecimalId;
  membership_state: 'joined';
  last_verified_at: Schemas['Timestamp'] | null;
};

export interface LocalAccountOption {
  id: TeamDecimalId;
  email: string;
  archived: boolean;
  account_status: string;
  team_memberships: AccountTeamMembershipBadge[];
}

interface AccountsRead {
  response: Response;
  rawText: string;
}

function normalizeMembershipList(raw: unknown): AccountTeamMembershipBadge[] {
  if (!Array.isArray(raw)) return [];
  const result: AccountTeamMembershipBadge[] = [];
  for (const item of raw) {
    if (!item || typeof item !== 'object') continue;
    const rec = item as Record<string, unknown>;
    const teamId = optionalTeamDecimalId(rec.team_id);
    if (!teamId) continue;
    if (rec.membership_state !== 'joined') continue;
    result.push({
      team_id: teamId,
      workspace_id: String(rec.workspace_id || ''),
      name: typeof rec.name === 'string' ? rec.name : null,
      display_name: rec.display_name ? String(rec.display_name) : null,
      role: (String(rec.role || 'unknown') as AccountTeamMembershipBadge['role']),
      membership_state: 'joined',
      last_verified_at: typeof rec.last_verified_at === 'string' ? rec.last_verified_at : null,
    });
  }
  return result;
}

export async function readTeamBindingAccounts(searchQuery: string, signal: AbortSignal): Promise<AccountsRead | undefined> {
  const params = new URLSearchParams({
    paged: '1',
    page: '1',
    page_size: '20',
    include_facets: '0',
    archived: 'all',
  });
  const q = searchQuery.trim();
  if (q) params.set('q', q);

  const response = await fetch(`/api/accounts?${params.toString()}`, {
    credentials: 'same-origin',
    headers: { Accept: 'application/json' },
    signal,
  });

  if (
    response.status === 401 ||
    (response.redirected &&
      new URL(response.url, window.location.origin).pathname === '/login')
  ) {
    const next = `${window.location.pathname}${window.location.search}${window.location.hash}`;
    window.location.assign(`/login?next=${encodeURIComponent(next)}`);
    return;
  }

  const rawText = await response.text();
  return { response, rawText };
}

export function parseTeamBindingAccounts({ response, rawText }: AccountsRead): LocalAccountOption[] {
  const parsed = rawText ? (parseTeamJson(rawText) as Record<string, unknown>) : null;
  if (!response.ok || !parsed || parsed.ok === false || !Array.isArray(parsed.items)) {
    const errMsg =
      (parsed && typeof parsed.error === 'string' && parsed.error) ||
      (parsed && typeof parsed.message === 'string' && parsed.message) ||
      `加载本地账号失败（HTTP ${response.status}）`;
    throw new Error(errMsg);
  }

  const mapped: LocalAccountOption[] = [];
  for (const rawItem of parsed.items) {
    if (!rawItem || typeof rawItem !== 'object') continue;
    const item = rawItem as Record<string, unknown>;
    const id = optionalTeamDecimalId(item.id);
    if (!id) continue;
    mapped.push({
      id,
      email: String(item.email || `账号 #${id}`),
      archived: Boolean(item.archived),
      account_status: String(item.account_status || '未知状态'),
      team_memberships: normalizeMembershipList(item.team_memberships),
    });
  }
  return mapped;
}
