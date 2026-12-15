import type { TeamInvitationFilters } from '../../api/teams/invitationRead';
import {
  TEAM_EXECUTION_LABELS,
  TEAM_JOIN_STAGE_LABELS,
  teamExecutionLabel,
  teamInvitationStateLabel,
  teamJoinStageLabel,
  teamMembershipLabel,
} from './statusLabels';

export const INVITATION_STATE_OPTIONS = [
  { value: 'not_sent', label: '未发邀请' },
  { value: 'pending', label: '待接受邀请' },
  { value: 'accepted', label: '邀请已接受' },
  { value: 'revoked', label: '邀请已撤回' },
  { value: 'expired', label: '邀请已过期' },
  { value: 'unconfirmed', label: '邀请待确认' },
];
export const MEMBERSHIP_STATE_OPTIONS = [
  { value: 'joined', label: '已加入' },
  { value: 'left', label: '已退出' },
  { value: 'unconfirmed', label: '待确认' },
];
export const EXECUTION_STATUS_OPTIONS = Object.entries(TEAM_EXECUTION_LABELS).map(([value, label]) => ({
  value,
  label,
}));
export const STAGE_OPTIONS = Object.entries(TEAM_JOIN_STAGE_LABELS).map(([value, label]) => ({
  value,
  label,
}));

export function invitationFilterChips(filters: TeamInvitationFilters) {
  const chips: Array<{ key: string; label: string; removeLabel: string }> = [];
  if (filters.joinRequestId) {
    chips.push({
      key: 'joinRequestId',
      label: `入组批次：#${filters.joinRequestId}`,
      removeLabel: '清除批次过滤',
    });
  }
  if (filters.q) {
    chips.push({ key: 'q', label: `关键词：${filters.q}`, removeLabel: '清除关键词筛选' });
  }
  if (filters.invitationState) {
    chips.push({
      key: 'invitationState',
      label: `邀请状态：${teamInvitationStateLabel(filters.invitationState)}`,
      removeLabel: '清除邀请状态筛选',
    });
  }
  if (filters.membershipState) {
    chips.push({
      key: 'membershipState',
      label: `成员状态：${teamMembershipLabel(filters.membershipState)}`,
      removeLabel: '清除成员状态筛选',
    });
  }
  if (filters.executionStatus) {
    chips.push({
      key: 'executionStatus',
      label: `执行状态：${teamExecutionLabel(filters.executionStatus)}`,
      removeLabel: '清除执行状态筛选',
    });
  }
  if (filters.stage) {
    chips.push({
      key: 'stage',
      label: `阶段：${teamJoinStageLabel(filters.stage)}`,
      removeLabel: '清除阶段筛选',
    });
  }
  return chips;
}
