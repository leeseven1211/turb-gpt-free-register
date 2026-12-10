import { TEAM_EXECUTION_LABELS, TEAM_JOIN_STAGE_LABELS, teamExecutionLabel,
  teamInvitationStateLabel, teamJoinStageLabel, teamMembershipLabel } from './statusLabels';

export interface TeamInvitationFilters {
  page: number;
  page_size: number;
  q: string;
  invitation_state: string;
  membership_state: string;
  execution_status: string;
  stage: string;
  join_request_id: string;
}

export const INVITATION_STATE_OPTIONS = [
  { value: 'not_sent', label: '未发邀请' }, { value: 'pending', label: '待接受邀请' },
  { value: 'accepted', label: '邀请已接受' }, { value: 'revoked', label: '邀请已撤回' },
  { value: 'expired', label: '邀请已过期' }, { value: 'unconfirmed', label: '邀请待确认' },
];
export const MEMBERSHIP_STATE_OPTIONS = [
  { value: 'joined', label: '已加入' }, { value: 'left', label: '已退出' },
  { value: 'unconfirmed', label: '待确认' },
];
export const EXECUTION_STATUS_OPTIONS = Object.entries(TEAM_EXECUTION_LABELS).map(([value, label]) => ({ value, label }));
export const STAGE_OPTIONS = Object.entries(TEAM_JOIN_STAGE_LABELS).map(([value, label]) => ({ value, label }));

export function invitationFilterChips(query: TeamInvitationFilters) {
  const chips: Array<{ key: string; label: string; removeLabel: string }> = [];
  if (query.join_request_id) {
    chips.push({
      key: 'join_request_id',
      label: `入组批次：#${query.join_request_id}`,
      removeLabel: '清除批次过滤',
    });
  }
  if (query.q) {
    chips.push({ key: 'q', label: `关键词：${query.q}`, removeLabel: '清除关键词筛选' });
  }
  if (query.invitation_state) {
    chips.push({
      key: 'invitation_state',
      label: `邀请状态：${teamInvitationStateLabel(query.invitation_state)}`,
      removeLabel: '清除邀请状态筛选',
    });
  }
  if (query.membership_state) {
    chips.push({
      key: 'membership_state',
      label: `成员状态：${teamMembershipLabel(query.membership_state)}`,
      removeLabel: '清除成员状态筛选',
    });
  }
  if (query.execution_status) {
    chips.push({
      key: 'execution_status',
      label: `执行状态：${teamExecutionLabel(query.execution_status)}`,
      removeLabel: '清除执行状态筛选',
    });
  }
  if (query.stage) {
    chips.push({
      key: 'stage',
      label: `阶段：${teamJoinStageLabel(query.stage)}`,
      removeLabel: '清除阶段筛选',
    });
  }
  return chips;
}
