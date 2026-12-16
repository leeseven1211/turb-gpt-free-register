import type { TeamMemberFilters } from '../../api/teams/memberRead';
import { teamMembershipLabel, teamRoleLabel } from './statusLabels';

export type { TeamMemberFilters };

export const ROLE_OPTIONS = [
  { value: 'owner', label: '所有者' },
  { value: 'admin', label: '管理员' },
  { value: 'member', label: '成员' },
  { value: 'unknown', label: '待核验' },
] as const;

export const MEMBERSHIP_STATE_OPTIONS = [
  { value: 'joined', label: '已加入' },
  { value: 'left', label: '已退出' },
  { value: 'unconfirmed', label: '待确认' },
] as const;

export const LINKED_OPTIONS = [
  { value: 'all', label: '全部成员' },
  { value: 'linked', label: '已关联本地账号' },
  { value: 'unlinked', label: '未关联本地账号' },
] as const;

export function teamMemberFilterChips(filters: TeamMemberFilters) {
  const chips: Array<{ key: string; label: string; removeLabel: string }> = [];
  if (filters.q) {
    chips.push({ key: 'q', label: `关键词：${filters.q}`, removeLabel: '清除关键词筛选' });
  }
  if (filters.linked !== 'all') {
    const label = LINKED_OPTIONS.find((o) => o.value === filters.linked)?.label ?? filters.linked;
    chips.push({ key: 'linked', label: `本地账号：${label}`, removeLabel: '清除本地账号筛选' });
  }
  if (filters.role) {
    chips.push({
      key: 'role',
      label: `角色：${teamRoleLabel(filters.role)}`,
      removeLabel: '清除角色筛选',
    });
  }
  if (filters.membershipState !== 'joined') {
    const label =
      MEMBERSHIP_STATE_OPTIONS.find((o) => o.value === filters.membershipState)?.label ??
      teamMembershipLabel(filters.membershipState);
    chips.push({
      key: 'membershipState',
      label: `成员状态：${label}`,
      removeLabel: '恢复默认仅查看已加入',
    });
  }
  return chips;
}
