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

export interface TeamMemberFilters {
  page: number;
  page_size: number;
  q: string;
  role: string;
  membership_state: string;
  linked: 'all' | 'linked' | 'unlinked';
}
