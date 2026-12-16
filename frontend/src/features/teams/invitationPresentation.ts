/** Team 邀请、入组阶段、执行状态与候选资格展示。 */
import type { TeamInvitationDTO } from './contracts';
import { teamReasonLabel, type BadgeTone } from './statusReasonLabels';

export const TEAM_MEMBERSHIP_LABELS: Readonly<Record<string, string>> = Object.freeze({
  joined: '已加入',
  left: '已退出',
  unconfirmed: '待确认',
});

export function teamMembershipLabel(state?: string | null): string {
  return TEAM_MEMBERSHIP_LABELS[state || 'unconfirmed'] || '待确认';
}

export function teamMembershipTone(state?: string | null): BadgeTone {
  return state === 'joined' ? 'success' : state === 'left' ? 'danger' : 'warning';
}

export const TEAM_INVITATION_LABELS: Readonly<Record<string, string>> = Object.freeze({
  not_sent: '未发邀请',
  pending: '待接受邀请',
  accepted: '邀请已接受',
  revoked: '邀请已撤回',
  expired: '邀请已过期',
  unconfirmed: '邀请待确认',
});

export function teamInvitationStateLabel(state?: string | null): string {
  return TEAM_INVITATION_LABELS[state || 'unconfirmed'] || '邀请待确认';
}

export const TEAM_EXECUTION_LABELS: Readonly<Record<string, string>> = Object.freeze({
  none: '未执行',
  queued: '排队中',
  running: '执行中',
  waiting: '等待中',
  cancelling: '正在取消',
  settling: '正在结算',
  stopping: '正在停止',
  success: '已完成',
  partial_success: '部分成功',
  failed: '执行失败',
  stopped: '已停止',
  cancelled: '已取消',
  interrupted: '执行中断',
  deactivated: '账号已停用',
  unsupported: '暂不支持',
});

export const TEAM_ACTIVE_EXECUTION_STATUSES = new Set([
  'queued',
  'running',
  'waiting',
  'cancelling',
  'settling',
  'stopping',
]);

export function teamExecutionLabel(status?: string | null): string {
  return TEAM_EXECUTION_LABELS[status || 'none'] || '状态待核对';
}

export function teamExecutionTone(status?: string | null): BadgeTone {
  return status === 'success'
    ? 'success'
    : TEAM_ACTIVE_EXECUTION_STATUSES.has(status || '')
      ? 'active'
      : status === 'failed' || status === 'deactivated'
        ? 'danger'
        : status === 'partial_success' || status === 'interrupted' || status === 'unsupported'
          ? 'warning'
          : 'neutral';
}

export const TEAM_JOIN_STAGE_LABELS: Readonly<Record<string, string>> = Object.freeze({
  queued: '排队等待',
  manager_verify: '核验母号权限',
  state_check: '核对业务事实',
  invite: '发送邀请',
  member_auth: '认证成员账号',
  accept: '接受邀请',
  member_verify: '核验成员关系',
  persist: '保存认证上下文',
  complete: '执行结束',
});

export function teamJoinStageLabel(stage?: string | null): string {
  return stage ? TEAM_JOIN_STAGE_LABELS[stage] || stage : '尚无活跃阶段';
}

export function formatInvitationBusinessFacts(
  row: Pick<TeamInvitationDTO, 'invitation_state' | 'membership_state'>,
): { primary: string; secondary: string; tone: BadgeTone } {
  return {
    primary: teamInvitationStateLabel(row.invitation_state),
    secondary: `成员：${teamMembershipLabel(row.membership_state)}`,
    tone:
      row.membership_state === 'joined'
        ? 'success'
        : row.invitation_state === 'pending'
          ? 'active'
          : row.invitation_state === 'revoked' || row.invitation_state === 'expired'
            ? 'danger'
            : 'neutral',
  };
}

type InvitationTarget = { account?: TeamInvitationDTO['account']; invite_only?: boolean };

export function isInviteOnlyInvitation(row: InvitationTarget): boolean {
  return row.invite_only === true || row.account === null;
}

export function formatInvitationExecutionFacts(
  row: Pick<TeamInvitationDTO, 'latest_execution'> & InvitationTarget,
): { primary: string; secondary: string; tone: BadgeTone } {
  const execution = row.latest_execution;
  const sendingLabel = isInviteOnlyInvitation(row)
    ? (
        { queued: '排队发送邀请', running: '正在发送邀请', waiting: '等待发送邀请' } as Record<string, string>
      )[execution.status]
    : undefined;
  return {
    primary: sendingLabel || teamExecutionLabel(execution.status),
    secondary: [
      teamJoinStageLabel(execution.stage),
      execution.waiting_reason_code ? teamReasonLabel(execution.waiting_reason_code) : '',
    ]
      .filter(Boolean)
      .join(' · '),
    tone: teamExecutionTone(execution.status),
  };
}

export function formatInvitationResultSummary(
  row: Pick<TeamInvitationDTO, 'latest_execution' | 'membership_state' | 'invitation_state'> &
    InvitationTarget,
): { label: string; secondary: string; detail: string; tone: BadgeTone } {
  const execution = row.latest_execution;
  const error = execution.error_info;
  if (error)
    return {
      label: teamReasonLabel(error.code, error),
      secondary: error.code,
      detail: error.message,
      tone: 'danger',
    };
  if (execution.waiting_reason_code)
    return {
      label: teamReasonLabel(execution.waiting_reason_code),
      secondary: '等待处理',
      detail: '',
      tone: 'warning',
    };
  if (row.membership_state === 'joined')
    return { label: '已确认入组', secondary: '', detail: '', tone: 'success' };
  if (TEAM_ACTIVE_EXECUTION_STATUSES.has(execution.status))
    return {
      label: isInviteOnlyInvitation(row) ? '正在发送邀请' : '正在处理加入',
      secondary: '',
      detail: '',
      tone: 'active',
    };
  if (isInviteOnlyInvitation(row) && row.invitation_state === 'pending')
    return { label: '等待对方接受', secondary: '由对方自行接受邀请', detail: '', tone: 'warning' };
  return {
    label: row.invitation_state === 'pending' ? '待接受邀请' : '—',
    secondary: row.invitation_state === 'pending' ? '可继续加入' : '',
    detail: '',
    tone: row.invitation_state === 'pending' ? 'warning' : 'neutral',
  };
}

export const CANDIDATE_ELIGIBILITY_BADGES: Readonly<Record<string, { label: string; tone: BadgeTone }>> =
  Object.freeze({
    new: { label: '可提交加入', tone: 'success' },
    resume_invite: { label: '续接已有邀请', tone: 'active' },
    already_member: { label: '已是本组成员', tone: 'neutral' },
    same_team_active: { label: '复用活跃执行', tone: 'active' },
    another_team: { label: '已属其他Team', tone: 'warning' },
    missing_auth: { label: '缺认证材料', tone: 'danger' },
    unavailable: { label: '账号不可用', tone: 'danger' },
  });
