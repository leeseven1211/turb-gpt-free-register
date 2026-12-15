import type { DeepReadonly } from 'vue';
import type { AccountViewRow } from './useAccounts';
import type {
  AccountCellModel,
  AccountHtmlCellKey,
  AccountMoreMenuModel,
  AccountRenderRow,
  EmailInvalidBadgeModel,
} from './presentation';

export interface AccountRenderedRowEntry {
  row: AccountRenderRow;
  id: string;
  cells: Record<AccountHtmlCellKey, AccountCellModel>;
  menu: AccountMoreMenuModel;
  invalidBadge: EmailInvalidBadgeModel | null;
  mobile: string;
  tone: string;
}

type TeamMembershipItem = NonNullable<AccountViewRow['team_memberships']>[number];

const teamRoleLabels: Record<string, string> = { owner: '所有者', admin: '管理员', member: '成员' };
const teamStateLabels: Record<string, string> = { unconfirmed: '待确认', left: '已退出' };

export function teamMembershipText(m: DeepReadonly<TeamMembershipItem>) {
  const name = m.display_name || m.name || m.workspace_id || `#${m.team_id}`;
  const role = teamRoleLabels[String(m.role || '').toLowerCase()] || '';
  const state = teamStateLabels[String(m.membership_state || '').toLowerCase()] || '';
  const meta = [role, state].filter(Boolean).join('·');
  return meta ? `${name} · ${meta}` : name;
}

export function teamMembershipTitle(m: DeepReadonly<TeamMembershipItem>) {
  const name = m.display_name || m.name || m.workspace_id || `#${m.team_id}`;
  const role = teamRoleLabels[String(m.role || '').toLowerCase()] || m.role || '待核验';
  const state =
    { joined: '已加入', unconfirmed: '待确认', left: '已退出' }[
      String(m.membership_state || '').toLowerCase()
    ] ||
    m.membership_state ||
    '未知';
  return `${name} · 角色：${role} · 状态：${state} · Team #${m.team_id}`;
}
